#!/usr/bin/env python3
"""
사진 자동 분류기 - 눈 감은 사진 / 초점 나간(흐린) 사진 골라내기

동작 방식
  1. MediaPipe Face Landmarker 로 사진 속 얼굴(최대 N명)을 찾는다.
  2. 눈 감음 판정: 얼굴마다 'eyeBlink' 점수(0~1)와 EAR(눈 세로/가로 비율)을 계산.
     한 명이라도 눈을 감고 있으면 그 사진은 '눈감음'으로 분류.
  3. 초점 판정: 얼굴 영역(얼굴이 없으면 사진 전체)의 라플라시안 분산으로 선명도 측정.
     배경이 흐린 인물 사진(아웃포커스)은 얼굴만 보므로 '흐림'으로 잘못 분류되지 않는다.

결과 폴더 (출력 폴더 아래)
  blurry/       초점 나간 사진
  eyes_closed/  눈 감은 사람이 있는 사진
  good/         정상 사진
  no_face/      얼굴이 없는 (선명한) 사진
  report.csv    사진별 판정 근거 수치

사용 예
  python photo_sorter.py 사진폴더
  python photo_sorter.py 사진폴더 -o 결과폴더 --move
  python photo_sorter.py 사진폴더 --blur-threshold 80 --blink-threshold 0.45
"""

from __future__ import annotations

import argparse
import csv
import shutil
import sys
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/face_landmarker/"
    "face_landmarker/float16/1/face_landmarker.task"
)
DEFAULT_MODEL_PATH = Path(__file__).resolve().parent / "models" / "face_landmarker.task"
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}

# MediaPipe 468점 얼굴 메시에서 눈 주변 6점 (p1..p6, EAR 공식용)
LEFT_EYE = [33, 160, 158, 133, 153, 144]
RIGHT_EYE = [362, 385, 387, 263, 373, 380]

CAT_BLURRY = "blurry"
CAT_CLOSED = "eyes_closed"
CAT_GOOD = "good"
CAT_NOFACE = "no_face"
CAT_ERROR = "error"


@dataclass
class Settings:
    blur_threshold: float = 50.0    # 이 값보다 선명도가 낮으면 흐림
    blink_threshold: float = 0.5    # eyeBlink 점수가 이 값 이상이면 감은 눈
    ear_threshold: float = 0.15     # EAR 이 이 값 이하이면 감은 눈
    max_faces: int = 10
    min_face_ratio: float = 0.0     # 사진 짧은 변 대비 이 비율보다 작은 얼굴은 무시


@dataclass
class FaceInfo:
    box: tuple[int, int, int, int]  # x0, y0, x1, y1
    blink_left: float
    blink_right: float
    ear_left: float
    ear_right: float
    sharpness: float
    eyes_closed: bool


@dataclass
class PhotoResult:
    path: Path
    category: str
    faces: list[FaceInfo] = field(default_factory=list)
    sharpness: float = 0.0
    error: str = ""


# ----------------------------------------------------------------- 유틸

def ensure_model(path: Path = DEFAULT_MODEL_PATH) -> Path:
    """모델 파일이 없으면 내려받는다."""
    if path.is_file() and path.stat().st_size > 0:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    print(f"[모델 다운로드] {MODEL_URL}")
    tmp = path.with_suffix(".part")
    urllib.request.urlretrieve(MODEL_URL, tmp)
    tmp.replace(path)
    return path


def load_image_rgb(path: Path) -> np.ndarray:
    """EXIF 회전 정보를 반영해 RGB 배열로 읽는다 (한글 경로도 OK)."""
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im)
        im = im.convert("RGB")
        return np.ascontiguousarray(np.asarray(im))


def sharpness_score(gray: np.ndarray, target: int = 500) -> float:
    """라플라시안 분산 기반 선명도. 큰 이미지는 긴 변을 target 으로 줄여 크기 영향을 줄인다."""
    h, w = gray.shape[:2]
    if h < 8 or w < 8:
        return 0.0
    scale = target / max(h, w)
    if scale < 1:  # 줄이기만 한다 (확대하면 보간 때문에 인위적으로 흐려짐)
        gray = cv2.resize(gray, (max(1, round(w * scale)), max(1, round(h * scale))),
                          interpolation=cv2.INTER_AREA)
    resized = gray
    return float(cv2.Laplacian(resized, cv2.CV_64F).var())


def eye_aspect_ratio(pts: np.ndarray) -> float:
    """EAR = (|p2-p6| + |p3-p5|) / (2|p1-p4|)"""
    p1, p2, p3, p4, p5, p6 = pts
    horiz = np.linalg.norm(p1 - p4)
    if horiz < 1e-6:
        return 0.0
    return float((np.linalg.norm(p2 - p6) + np.linalg.norm(p3 - p5)) / (2.0 * horiz))


def iter_images(folder: Path, recursive: bool, exclude: Path | None = None):
    pattern = "**/*" if recursive else "*"
    for p in sorted(folder.glob(pattern)):
        if exclude is not None and exclude in p.parents:
            continue
        if p.is_file() and p.suffix.lower() in IMAGE_EXTS:
            yield p


# ----------------------------------------------------------------- 분석기

class PhotoAnalyzer:
    def __init__(self, settings: Settings | None = None, model_path: Path | None = None):
        from mediapipe.tasks.python import BaseOptions, vision

        self.s = settings or Settings()
        model = ensure_model(model_path or DEFAULT_MODEL_PATH)
        opts = vision.FaceLandmarkerOptions(
            base_options=BaseOptions(model_asset_buffer=model.read_bytes()),
            running_mode=vision.RunningMode.IMAGE,
            num_faces=self.s.max_faces,
            output_face_blendshapes=True,
            min_face_detection_confidence=0.5,
            min_face_presence_confidence=0.5,
        )
        self._landmarker = vision.FaceLandmarker.create_from_options(opts)

    def close(self):
        self._landmarker.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def _detect(self, rgb: np.ndarray):
        import mediapipe as mp

        # 아주 큰 사진은 검출용으로 줄인다 (좌표는 정규화 값이라 그대로 사용 가능)
        h, w = rgb.shape[:2]
        scale = 1600 / max(h, w)
        small = rgb if scale >= 1 else cv2.resize(
            rgb, (round(w * scale), round(h * scale)), interpolation=cv2.INTER_AREA)
        mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(small))
        return self._landmarker.detect(mp_img)

    def analyze_array(self, rgb: np.ndarray, path: Path | None = None) -> PhotoResult:
        s = self.s
        h, w = rgb.shape[:2]
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        result = self._detect(rgb)

        faces: list[FaceInfo] = []
        for i, lms in enumerate(result.face_landmarks):
            pts = np.array([[lm.x * w, lm.y * h] for lm in lms], dtype=np.float64)
            x0, y0 = np.floor(pts.min(axis=0)).astype(int)
            x1, y1 = np.ceil(pts.max(axis=0)).astype(int)
            x0, y0 = max(0, x0), max(0, y0)
            x1, y1 = min(w, x1), min(h, y1)
            if x1 - x0 < 8 or y1 - y0 < 8:
                continue
            if min(x1 - x0, y1 - y0) < s.min_face_ratio * min(h, w):
                continue

            blink = {"eyeBlinkLeft": 0.0, "eyeBlinkRight": 0.0}
            if result.face_blendshapes and i < len(result.face_blendshapes):
                for c in result.face_blendshapes[i]:
                    if c.category_name in blink:
                        blink[c.category_name] = float(c.score)

            ear_l = eye_aspect_ratio(pts[LEFT_EYE])
            ear_r = eye_aspect_ratio(pts[RIGHT_EYE])
            blink_l, blink_r = blink["eyeBlinkLeft"], blink["eyeBlinkRight"]

            # 두 눈 모두 감겨야 '눈 감음' (윙크/한쪽 오검출 방지).
            # 각 눈은 blink 점수 또는 EAR 중 하나라도 기준을 넘으면 감은 것으로 본다.
            left_closed = blink_l >= s.blink_threshold or ear_l <= s.ear_threshold
            right_closed = blink_r >= s.blink_threshold or ear_r <= s.ear_threshold
            closed = left_closed and right_closed

            faces.append(FaceInfo(
                box=(int(x0), int(y0), int(x1), int(y1)),
                blink_left=blink_l, blink_right=blink_r,
                ear_left=ear_l, ear_right=ear_r,
                sharpness=sharpness_score(gray[y0:y1, x0:x1], target=300),
                eyes_closed=closed,
            ))

        if faces:
            # 가장 선명한 얼굴 기준: 한 명이라도 초점이 맞았다면 초점 실패 아님
            sharp = max(f.sharpness for f in faces)
        else:
            sharp = sharpness_score(gray)

        if sharp < s.blur_threshold:
            cat = CAT_BLURRY
        elif not faces:
            cat = CAT_NOFACE
        elif any(f.eyes_closed for f in faces):
            cat = CAT_CLOSED
        else:
            cat = CAT_GOOD
        return PhotoResult(path=path or Path("<array>"), category=cat, faces=faces, sharpness=sharp)

    def analyze_file(self, path: Path) -> PhotoResult:
        try:
            return self.analyze_array(load_image_rgb(path), path)
        except Exception as e:  # 깨진 파일 등은 건너뛰고 기록만
            return PhotoResult(path=path, category=CAT_ERROR, error=f"{type(e).__name__}: {e}")


# ----------------------------------------------------------------- 실행

def unique_dest(dest_dir: Path, name: str) -> Path:
    dest = dest_dir / name
    stem, suffix = Path(name).stem, Path(name).suffix
    n = 1
    while dest.exists():
        dest = dest_dir / f"{stem}_{n}{suffix}"
        n += 1
    return dest


def sort_photos(src: Path, out: Path, settings: Settings, move: bool = False,
                recursive: bool = False, dry_run: bool = False,
                model_path: Path | None = None) -> list[PhotoResult]:
    src, out = src.resolve(), out.resolve()
    images = list(iter_images(src, recursive, exclude=out))
    if not images:
        print(f"이미지가 없습니다: {src}")
        return []

    results: list[PhotoResult] = []
    with PhotoAnalyzer(settings, model_path) as analyzer:
        for idx, p in enumerate(images, 1):
            r = analyzer.analyze_file(p)
            results.append(r)
            extra = f" ({r.error})" if r.error else ""
            print(f"[{idx}/{len(images)}] {r.category:<12} 얼굴 {len(r.faces)}명  "
                  f"선명도 {r.sharpness:7.1f}  {p.name}{extra}")
            if dry_run:
                continue
            dest_dir = out / r.category
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest = unique_dest(dest_dir, p.name)
            (shutil.move if move else shutil.copy2)(str(p), str(dest))

    if not dry_run:
        write_report(results, out / "report.csv")

    counts: dict[str, int] = {}
    for r in results:
        counts[r.category] = counts.get(r.category, 0) + 1
    print("\n=== 요약 ===")
    for cat in (CAT_GOOD, CAT_CLOSED, CAT_BLURRY, CAT_NOFACE, CAT_ERROR):
        if cat in counts:
            print(f"  {cat:<12} {counts[cat]}")
    if not dry_run:
        print(f"결과 폴더: {out}")
    return results


def write_report(results: list[PhotoResult], path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:  # 엑셀 한글 호환
        w = csv.writer(f)
        w.writerow(["file", "category", "faces", "sharpness",
                    "min_blink_score", "min_ear", "closed_faces", "error"])
        for r in results:
            if r.faces:
                min_blink = min(min(fc.blink_left, fc.blink_right) for fc in r.faces)
                min_ear = min(min(fc.ear_left, fc.ear_right) for fc in r.faces)
                closed = sum(fc.eyes_closed for fc in r.faces)
                w.writerow([r.path.name, r.category, len(r.faces), f"{r.sharpness:.1f}",
                            f"{min_blink:.3f}", f"{min_ear:.3f}", closed, r.error])
            else:
                w.writerow([r.path.name, r.category, 0, f"{r.sharpness:.1f}",
                            "", "", 0, r.error])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="눈 감은 사진 / 초점 나간 사진 자동 분류")
    ap.add_argument("input", type=Path, help="사진이 들어있는 폴더")
    ap.add_argument("-o", "--output", type=Path, help="결과 폴더 (기본: 입력폴더/sorted)")
    ap.add_argument("--move", action="store_true", help="복사 대신 이동")
    ap.add_argument("-r", "--recursive", action="store_true", help="하위 폴더까지 검사")
    ap.add_argument("--dry-run", action="store_true", help="파일은 건드리지 않고 판정만 출력")
    ap.add_argument("--blur-threshold", type=float, default=Settings.blur_threshold,
                    help="선명도 기준 (낮을수록 관대, 기본 %(default)s)")
    ap.add_argument("--blink-threshold", type=float, default=Settings.blink_threshold,
                    help="눈 감음 점수 기준 0~1 (높을수록 관대, 기본 %(default)s)")
    ap.add_argument("--ear-threshold", type=float, default=Settings.ear_threshold,
                    help="EAR 기준 (낮을수록 관대, 기본 %(default)s)")
    ap.add_argument("--max-faces", type=int, default=Settings.max_faces)
    ap.add_argument("--min-face-ratio", type=float, default=Settings.min_face_ratio,
                    help="사진 짧은 변 대비 이보다 작은 얼굴(배경 인물)은 무시, 예: 0.05")
    ap.add_argument("--model", type=Path, default=None, help="face_landmarker.task 경로")
    a = ap.parse_args(argv)

    if not a.input.is_dir():
        print(f"폴더를 찾을 수 없습니다: {a.input}", file=sys.stderr)
        return 1
    settings = Settings(a.blur_threshold, a.blink_threshold, a.ear_threshold,
                        a.max_faces, a.min_face_ratio)
    sort_photos(a.input, a.output or (a.input / "sorted"), settings,
                move=a.move, recursive=a.recursive, dry_run=a.dry_run, model_path=a.model)
    return 0


if __name__ == "__main__":
    sys.exit(main())
