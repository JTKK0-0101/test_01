#!/usr/bin/env python3
"""
웨딩 사진 정리기 - 장면 분류 + 연사 묶기 + 베스트컷 추천

동작 방식
  1. 촬영 시간(EXIF DateTimeOriginal + 1/100초)을 읽어 시간순으로 정렬한다.
  2. 장면 분류: 앞 사진과 촬영 간격이 --scene-gap(분)보다 크면 새 장면으로 나눈다.
     장면 이름은 --scene-names 로 순서대로 붙인다 (예: 신부대기실,입장,본식,단체,하객).
  3. 연사 묶기: 간격이 --burst-gap(초) 이하이고 화면이 비슷하면 같은 연사로 묶는다.
  4. 각 연사(또는 단독 사진)마다 photo_sorter 의 눈 감음/초점 판정으로 점수를 매겨
     베스트컷 1장을 고른다.

결과 폴더
  01_신부대기실/
     best/      연사 대표컷 + 문제없는 단독 사진        -> 먼저 보면 되는 사진
     burst/     연사 중 대표가 아닌 나머지 컷           -> 필요하면 비교
     review/    연사 전체(또는 단독 사진)가 흐림/눈감음 -> 다시 못 찍는 순간일 수 있으니 직접 확인
     rejected/  대표보다 못한 흐림/눈감음 컷
  02_입장/ ...
  report.csv    사진별 촬영시각, 장면, 연사번호, 판정, 점수

사용 예
  python wedding_organizer.py 사진폴더 --dry-run           # 장면 목록만 미리 보기
  python wedding_organizer.py 사진폴더 --scene-names 신부대기실,입장,본식,단체,하객
  python wedding_organizer.py 사진폴더 -o 결과 --scene-gap 3 --move
"""

from __future__ import annotations

import argparse
import csv
import math
import shutil
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

import photo_sorter as ps

EXIF_IFD = 0x8769
TAG_DATETIME = 306              # IFD0 DateTime (수정 시각일 수 있음)
TAG_DATETIME_ORIGINAL = 36867   # 촬영 시각
TAG_SUBSEC_ORIGINAL = 37521     # 촬영 시각의 1초 미만 부분

FOLDER_BEST = "best"
FOLDER_BURST = "burst"
FOLDER_REVIEW = "review"
FOLDER_REJECTED = "rejected"


@dataclass
class Photo:
    path: Path
    time: datetime
    time_source: str            # exif / exif_modified / file_mtime
    result: ps.PhotoResult | None = None
    dhash: int = 0
    score: float = 0.0
    scene: int = 0
    burst: int = 0
    burst_size: int = 1
    folder: str = ""


# ----------------------------------------------------------------- 촬영 시각

def _parse_exif_time(value, subsec=None) -> datetime | None:
    if not value:
        return None
    try:
        t = datetime.strptime(str(value).strip().rstrip("\x00")[:19], "%Y:%m:%d %H:%M:%S")
    except ValueError:
        return None
    if subsec:
        digits = "".join(ch for ch in str(subsec) if ch.isdigit())
        if digits:
            t = t.replace(microsecond=int(digits[:6].ljust(6, "0")))
    return t


def capture_time(path: Path) -> tuple[datetime, str]:
    """EXIF 촬영 시각을 읽는다. 없으면 파일 수정 시각."""
    try:
        with Image.open(path) as im:
            exif = im.getexif()
            sub = exif.get_ifd(EXIF_IFD)
            t = _parse_exif_time(sub.get(TAG_DATETIME_ORIGINAL), sub.get(TAG_SUBSEC_ORIGINAL))
            if t:
                return t, "exif"
            t = _parse_exif_time(exif.get(TAG_DATETIME))
            if t:
                return t, "exif_modified"
    except Exception:
        pass
    return datetime.fromtimestamp(path.stat().st_mtime), "file_mtime"


# ----------------------------------------------------------------- 유사도

def dhash(rgb: np.ndarray, size: int = 8) -> int:
    """차이 해시(64비트). 비슷한 장면이면 해밍거리가 작다."""
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    small = cv2.resize(gray, (size + 1, size), interpolation=cv2.INTER_AREA)
    bits = (small[:, 1:] > small[:, :-1]).flatten()
    return int("".join("1" if b else "0" for b in bits), 2)


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


# ----------------------------------------------------------------- 점수

def quality_score(r: ps.PhotoResult) -> float:
    """베스트컷 고르기용 점수. 높을수록 좋음."""
    if r.category == ps.CAT_ERROR:
        return -1.0
    base = {ps.CAT_GOOD: 100.0, ps.CAT_NOFACE: 90.0,
            ps.CAT_CLOSED: 40.0, ps.CAT_BLURRY: 0.0}[r.category]
    closed = sum(f.eyes_closed for f in r.faces)
    # 눈 감은 사람 수가 적을수록, 선명할수록, 눈을 크게 뜰수록 가점
    open_bonus = 0.0
    if r.faces:
        open_bonus = 5.0 * (1.0 - float(np.mean(
            [max(f.blink_left, f.blink_right) for f in r.faces])))
    return base - 10.0 * closed + 8.0 * math.log10(1.0 + r.sharpness) + open_bonus


def is_problem(r: ps.PhotoResult) -> bool:
    return r.category in (ps.CAT_BLURRY, ps.CAT_CLOSED, ps.CAT_ERROR)


# ----------------------------------------------------------------- 그룹핑

def assign_scenes(photos: list[Photo], scene_gap_min: float) -> int:
    """시간순 정렬된 사진에 장면 번호(1부터)를 붙이고 장면 수를 돌려준다."""
    scene = 0
    prev = None
    for p in photos:
        if prev is None or (p.time - prev.time).total_seconds() > scene_gap_min * 60:
            scene += 1
        p.scene = scene
        prev = p
    return scene


def assign_bursts(photos: list[Photo], burst_gap_s: float, max_hamming: int) -> None:
    """같은 장면 안에서, 간격이 짧고 화면이 비슷한 연속 사진을 한 연사로 묶는다."""
    burst = 0
    prev = None
    for p in photos:
        same = (
            prev is not None
            and prev.scene == p.scene
            and (p.time - prev.time).total_seconds() <= burst_gap_s
            and hamming(prev.dhash, p.dhash) <= max_hamming
        )
        if not same:
            burst += 1
        p.burst = burst
        prev = p
    sizes: dict[int, int] = {}
    for p in photos:
        sizes[p.burst] = sizes.get(p.burst, 0) + 1
    for p in photos:
        p.burst_size = sizes[p.burst]


def choose_folders(photos: list[Photo]) -> None:
    """연사마다 베스트컷을 고르고 결과 폴더(best/burst/review/rejected)를 정한다."""
    groups: dict[int, list[Photo]] = {}
    for p in photos:
        groups.setdefault(p.burst, []).append(p)
    for members in groups.values():
        best = max(members, key=lambda p: p.score)
        for p in members:
            if p is best:
                # 연사 전체가 문제 있으면 버리지 말고 사람이 확인하도록
                p.folder = FOLDER_REVIEW if is_problem(p.result) else FOLDER_BEST
            else:
                p.folder = FOLDER_REJECTED if is_problem(p.result) else FOLDER_BURST


def scene_folder_name(scene: int, photos_in_scene: list[Photo], names: list[str]) -> str:
    if scene - 1 < len(names) and names[scene - 1].strip():
        label = names[scene - 1].strip()
    else:
        t0 = photos_in_scene[0].time
        t1 = photos_in_scene[-1].time
        label = f"{t0:%H%M}-{t1:%H%M}"
    for ch in '\\/:*?"<>|':  # 윈도우 폴더명 금지 문자
        label = label.replace(ch, "_")
    return f"{scene:02d}_{label}"


# ----------------------------------------------------------------- 실행

def analyze_folder(src: Path, settings: ps.Settings, recursive: bool,
                   exclude: Path | None, model_path: Path | None) -> list[Photo]:
    images = list(ps.iter_images(src, recursive, exclude=exclude))
    photos: list[Photo] = []
    if not images:
        return photos
    with ps.PhotoAnalyzer(settings, model_path) as analyzer:
        for idx, path in enumerate(images, 1):
            t, source = capture_time(path)
            p = Photo(path=path, time=t, time_source=source)
            try:
                rgb = ps.load_image_rgb(path)
                p.result = analyzer.analyze_array(rgb, path)
                p.dhash = dhash(rgb)
            except Exception as e:
                p.result = ps.PhotoResult(path=path, category=ps.CAT_ERROR,
                                          error=f"{type(e).__name__}: {e}")
            p.score = quality_score(p.result)
            photos.append(p)
            print(f"\r분석 중 {idx}/{len(images)}", end="", flush=True)
    print()
    # 같은 시각이면 파일명 순 (연사 번호가 파일명에 반영되는 카메라가 많음)
    photos.sort(key=lambda p: (p.time, p.path.name))
    return photos


def organize(src: Path, out: Path, settings: ps.Settings, scene_gap_min: float = 5.0,
             burst_gap_s: float = 1.5, max_hamming: int = 20,
             scene_names: list[str] | None = None, move: bool = False,
             recursive: bool = False, dry_run: bool = False,
             model_path: Path | None = None) -> list[Photo]:
    src, out = src.resolve(), out.resolve()
    photos = analyze_folder(src, settings, recursive, out, model_path)
    if not photos:
        print(f"이미지가 없습니다: {src}")
        return []

    n_scenes = assign_scenes(photos, scene_gap_min)
    assign_bursts(photos, burst_gap_s, max_hamming)
    choose_folders(photos)

    by_scene: dict[int, list[Photo]] = {}
    for p in photos:
        by_scene.setdefault(p.scene, []).append(p)
    names = scene_names or []
    scene_dirs = {s: scene_folder_name(s, ps_, names) for s, ps_ in by_scene.items()}

    no_exif = sum(p.time_source != "exif" for p in photos)
    if no_exif:
        print(f"주의: {no_exif}장은 EXIF 촬영 시각이 없어 다른 시각으로 정렬했습니다 (report.csv 의 time_source 확인).")

    print(f"\n=== 장면 {n_scenes}개 (간격 {scene_gap_min:g}분 기준) ===")
    for s, members in by_scene.items():
        bursts = {p.burst for p in members if p.burst_size > 1}
        cnt = {f: sum(p.folder == f for p in members)
               for f in (FOLDER_BEST, FOLDER_BURST, FOLDER_REVIEW, FOLDER_REJECTED)}
        print(f"  {scene_dirs[s]:<24} {members[0].time:%H:%M:%S}~{members[-1].time:%H:%M:%S}  "
              f"{len(members):4d}장  연사 {len(bursts)}묶음  "
              f"best {cnt[FOLDER_BEST]} / burst {cnt[FOLDER_BURST]} / "
              f"review {cnt[FOLDER_REVIEW]} / rejected {cnt[FOLDER_REJECTED]}")
    if scene_names and len(scene_names) != n_scenes:
        print(f"주의: 장면 이름 {len(scene_names)}개, 실제 장면 {n_scenes}개 - "
              f"--scene-gap 을 조정하거나 이름 개수를 맞춰 주세요.")

    if dry_run:
        return photos

    for p in photos:
        dest_dir = out / scene_dirs[p.scene] / p.folder
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = ps.unique_dest(dest_dir, p.path.name)
        (shutil.move if move else shutil.copy2)(str(p.path), str(dest))

    write_report(photos, scene_dirs, out / "report.csv")
    print(f"\n결과 폴더: {out}")
    return photos


def write_report(photos: list[Photo], scene_dirs: dict[int, str], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["file", "time", "time_source", "scene", "burst", "burst_size",
                    "folder", "category", "score", "faces", "closed_faces", "sharpness", "error"])
        for p in photos:
            r = p.result
            w.writerow([p.path.name, p.time.isoformat(sep=" ", timespec="milliseconds"),
                        p.time_source, scene_dirs[p.scene], p.burst, p.burst_size,
                        p.folder, r.category, f"{p.score:.1f}", len(r.faces),
                        sum(fc.eyes_closed for fc in r.faces), f"{r.sharpness:.1f}", r.error])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="웨딩 사진 장면 분류 + 연사 묶기 + 베스트컷 추천")
    ap.add_argument("input", type=Path, help="사진 폴더")
    ap.add_argument("-o", "--output", type=Path, help="결과 폴더 (기본: 입력폴더/organized)")
    ap.add_argument("--scene-gap", type=float, default=5.0,
                    help="이 시간(분)보다 촬영 간격이 길면 새 장면 (기본 %(default)s)")
    ap.add_argument("--scene-names", type=str, default="",
                    help="장면 이름을 순서대로 쉼표로 구분, 예: 신부대기실,입장,본식")
    ap.add_argument("--burst-gap", type=float, default=1.5,
                    help="이 시간(초) 이내로 이어 찍힌 비슷한 사진은 연사로 묶음 (기본 %(default)s)")
    ap.add_argument("--burst-similarity", type=int, default=20,
                    help="연사 판정 화면 차이 허용치 0~64 (클수록 관대, 기본 %(default)s)")
    ap.add_argument("--move", action="store_true", help="복사 대신 이동")
    ap.add_argument("-r", "--recursive", action="store_true", help="하위 폴더까지 검사")
    ap.add_argument("--dry-run", action="store_true", help="파일은 그대로 두고 장면 목록만 출력")
    ap.add_argument("--blur-threshold", type=float, default=ps.Settings.blur_threshold)
    ap.add_argument("--blink-threshold", type=float, default=ps.Settings.blink_threshold)
    ap.add_argument("--ear-threshold", type=float, default=ps.Settings.ear_threshold)
    ap.add_argument("--min-face-ratio", type=float, default=ps.Settings.min_face_ratio)
    ap.add_argument("--model", type=Path, default=None)
    a = ap.parse_args(argv)

    if not a.input.is_dir():
        print(f"폴더를 찾을 수 없습니다: {a.input}", file=sys.stderr)
        return 1
    settings = ps.Settings(blur_threshold=a.blur_threshold, blink_threshold=a.blink_threshold,
                           ear_threshold=a.ear_threshold, min_face_ratio=a.min_face_ratio)
    names = [n for n in a.scene_names.split(",")] if a.scene_names else []
    organize(a.input, a.output or (a.input / "organized"), settings,
             scene_gap_min=a.scene_gap, burst_gap_s=a.burst_gap,
             max_hamming=a.burst_similarity, scene_names=names, move=a.move,
             recursive=a.recursive, dry_run=a.dry_run, model_path=a.model)
    return 0


if __name__ == "__main__":
    sys.exit(main())
