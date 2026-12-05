"""photo_sorter 테스트.

tests/data/portrait.jpg (미국 정부 공식 초상, 퍼블릭 도메인)를 바탕으로
  - 원본          -> good
  - 가우시안 블러  -> blurry
  - 눈 부분을 지우고 감은 눈꺼풀 선을 그린 합성 -> eyes_closed
  - 얼굴 없는 선명한 무늬 -> no_face
  - 깨진 파일     -> error
를 확인한다.
"""

import csv
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import photo_sorter as ps  # noqa: E402

DATA = Path(__file__).parent / "data"

# 얼굴 메시의 눈 윤곽 / 아래 눈꺼풀 인덱스
LEFT_EYE_RING = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
RIGHT_EYE_RING = [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398]
LEFT_LOWER = [33, 7, 163, 144, 145, 153, 154, 155, 133]
RIGHT_LOWER = [362, 382, 381, 380, 374, 373, 390, 249, 263]


@pytest.fixture(scope="session")
def analyzer():
    with ps.PhotoAnalyzer() as a:
        yield a


@pytest.fixture(scope="session")
def portrait():
    return ps.load_image_rgb(DATA / "portrait.jpg")


def make_blurry(rgb, sigma=3.0):
    return cv2.GaussianBlur(rgb, (0, 0), sigma)


def make_eyes_closed(analyzer, rgb):
    """눈을 주변 피부로 메우고 감은 눈꺼풀 선을 그린 합성 이미지."""
    h, w = rgb.shape[:2]
    res = analyzer._detect(rgb)
    assert res.face_landmarks, "합성용 얼굴 검출 실패"
    out = rgb.copy()
    for lms in res.face_landmarks:
        pts = np.array([[lm.x * w, lm.y * h] for lm in lms])
        mask = np.zeros((h, w), np.uint8)
        for ring in (LEFT_EYE_RING, RIGHT_EYE_RING):
            cv2.fillPoly(mask, [pts[ring].astype(np.int32)], 255)
        mask = cv2.dilate(mask, np.ones((5, 5), np.uint8), iterations=2)
        out = cv2.inpaint(out, mask, 7, cv2.INPAINT_TELEA)
        for lid in (LEFT_LOWER, RIGHT_LOWER):
            cv2.polylines(out, [pts[lid].astype(np.int32)], False, (60, 40, 40),
                          max(1, w // 300), cv2.LINE_AA)
    return out


def make_no_face(size=600):
    rng = np.random.default_rng(0)
    img = np.full((size, size, 3), 200, np.uint8)
    for _ in range(80):  # 선명한 도형 무늬
        x, y = rng.integers(0, size, 2)
        r = int(rng.integers(5, 60))
        color = tuple(int(c) for c in rng.integers(0, 255, 3))
        cv2.rectangle(img, (int(x), int(y)), (int(x) + r, int(y) + r), color, -1)
    return img


# ------------------------------------------------------------ 단위 테스트

def test_ear_open_vs_closed():
    open_eye = np.array([[0, 0], [3, -2], [7, -2], [10, 0], [7, 2], [3, 2]], float)
    closed_eye = np.array([[0, 0], [3, -0.2], [7, -0.2], [10, 0], [7, 0.2], [3, 0.2]], float)
    assert ps.eye_aspect_ratio(open_eye) == pytest.approx(0.4)
    assert ps.eye_aspect_ratio(closed_eye) < 0.05


def test_sharpness_drops_with_blur(portrait):
    gray = cv2.cvtColor(portrait, cv2.COLOR_RGB2GRAY)
    assert ps.sharpness_score(gray) > 5 * ps.sharpness_score(cv2.GaussianBlur(gray, (0, 0), 3))


def test_sharpness_tiny_image():
    assert ps.sharpness_score(np.zeros((3, 3), np.uint8)) == 0.0


# ------------------------------------------------------------ 분류 테스트

def test_sharp_open_eyes_is_good(analyzer, portrait):
    r = analyzer.analyze_array(portrait)
    assert len(r.faces) == 1
    assert r.category == ps.CAT_GOOD
    assert not r.faces[0].eyes_closed


@pytest.mark.parametrize("sigma", [2.0, 3.0, 6.0])
def test_blurred_is_blurry(analyzer, portrait, sigma):
    assert analyzer.analyze_array(make_blurry(portrait, sigma)).category == ps.CAT_BLURRY


def test_closed_eyes_detected(analyzer, portrait):
    r = analyzer.analyze_array(make_eyes_closed(analyzer, portrait))
    assert len(r.faces) == 1
    assert r.faces[0].eyes_closed
    assert r.category == ps.CAT_CLOSED


def test_blurry_takes_priority_over_closed(analyzer, portrait):
    img = make_blurry(make_eyes_closed(analyzer, portrait), 4.0)
    assert analyzer.analyze_array(img).category == ps.CAT_BLURRY


def test_no_face(analyzer):
    r = analyzer.analyze_array(make_no_face())
    assert r.faces == []
    assert r.category == ps.CAT_NOFACE


def test_broken_file_is_error(analyzer, tmp_path):
    bad = tmp_path / "broken.jpg"
    bad.write_bytes(b"not an image")
    r = analyzer.analyze_file(bad)
    assert r.category == ps.CAT_ERROR and r.error


def test_exif_rotation_is_applied(analyzer, portrait, tmp_path):
    # 옆으로 누운 픽셀 + EXIF Orientation=6(시계 90도) -> 바로 세워 읽혀야 얼굴 검출
    rotated = np.ascontiguousarray(np.rot90(portrait, k=1))
    p = tmp_path / "rotated.jpg"
    exif = Image.Exif()
    exif[0x0112] = 6
    Image.fromarray(rotated).save(p, exif=exif)
    loaded = ps.load_image_rgb(p)
    assert loaded.shape == portrait.shape
    assert analyzer.analyze_file(p).category == ps.CAT_GOOD


# ------------------------------------------------------------ 폴더 전체 실행

def test_sort_photos_end_to_end(analyzer, portrait, tmp_path):
    src = tmp_path / "사진"  # 한글 경로
    src.mkdir()
    Image.fromarray(portrait).save(src / "정상.jpg", quality=95)
    Image.fromarray(make_blurry(portrait)).save(src / "흐림.jpg", quality=95)
    Image.fromarray(make_eyes_closed(analyzer, portrait)).save(src / "눈감음.png")
    Image.fromarray(make_no_face()).save(src / "풍경.png")
    (src / "깨짐.jpg").write_bytes(b"\x00\x01")
    (src / "메모.txt").write_text("이미지 아님")

    out = tmp_path / "결과"
    rc = ps.main([str(src), "-o", str(out)])
    assert rc == 0

    def names(cat):
        return sorted(p.name for p in (out / cat).iterdir()) if (out / cat).exists() else []

    assert names(ps.CAT_GOOD) == ["정상.jpg"]
    assert names(ps.CAT_BLURRY) == ["흐림.jpg"]
    assert names(ps.CAT_CLOSED) == ["눈감음.png"]
    assert names(ps.CAT_NOFACE) == ["풍경.png"]
    assert names(ps.CAT_ERROR) == ["깨짐.jpg"]
    # 기본은 복사: 원본 유지
    assert (src / "정상.jpg").exists()

    with open(out / "report.csv", encoding="utf-8-sig") as f:
        rows = {r["file"]: r for r in csv.DictReader(f)}
    assert len(rows) == 5
    assert rows["눈감음.png"]["category"] == ps.CAT_CLOSED


def test_move_and_rerun_skips_output_folder(portrait, tmp_path):
    src = tmp_path / "in"
    src.mkdir()
    Image.fromarray(portrait).save(src / "a.jpg")
    out = src / "sorted"  # 기본 출력 위치 (입력 폴더 안)
    assert ps.main([str(src), "--move", "-r"]) == 0
    assert not (src / "a.jpg").exists()
    assert (out / ps.CAT_GOOD / "a.jpg").exists()
    # 다시 실행해도 sorted 폴더 안 사진을 재분류하지 않는다
    assert ps.main([str(src), "-r"]) == 0
    assert (out / ps.CAT_GOOD / "a.jpg").exists()
    assert not (out / ps.CAT_GOOD / "a_1.jpg").exists()


def test_dry_run_does_not_touch_files(portrait, tmp_path):
    src = tmp_path / "in"
    src.mkdir()
    Image.fromarray(portrait).save(src / "a.jpg")
    assert ps.main([str(src), "--dry-run"]) == 0
    assert (src / "a.jpg").exists()
    assert not (src / "sorted").exists()


def test_missing_input_folder(tmp_path):
    assert ps.main([str(tmp_path / "없음")]) == 1
