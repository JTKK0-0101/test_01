"""wedding_organizer 테스트: 촬영 시각 읽기, 장면 분류, 연사 묶기, 베스트컷 선택."""

import csv
import sys
from datetime import datetime, timedelta
from pathlib import Path

import cv2
import numpy as np
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).parent))

import photo_sorter as ps  # noqa: E402
import wedding_organizer as wo  # noqa: E402
from test_photo_sorter import make_blurry, make_eyes_closed, make_no_face  # noqa: E402

DATA = Path(__file__).parent / "data"
T0 = datetime(2026, 5, 2, 11, 0, 0)


def save_with_time(rgb, path: Path, t: datetime | None):
    exif = Image.Exif()
    if t is not None:
        ifd = exif.get_ifd(wo.EXIF_IFD)
        ifd[wo.TAG_DATETIME_ORIGINAL] = t.strftime("%Y:%m:%d %H:%M:%S")
        ifd[wo.TAG_SUBSEC_ORIGINAL] = f"{t.microsecond // 10000:02d}"
    Image.fromarray(rgb).save(path, quality=95, exif=exif)


def shift(rgb, dx):
    """연사처럼 살짝 움직인 프레임."""
    m = np.float32([[1, 0, dx], [0, 1, 0]])
    return cv2.warpAffine(rgb, m, (rgb.shape[1], rgb.shape[0]), borderMode=cv2.BORDER_REFLECT)


@pytest.fixture(scope="module")
def analyzer():
    with ps.PhotoAnalyzer() as a:
        yield a


@pytest.fixture(scope="module")
def portrait():
    return ps.load_image_rgb(DATA / "portrait.jpg")


@pytest.fixture(scope="module")
def shoot(tmp_path_factory, analyzer, portrait):
    """가상의 웨딩 촬영 폴더.

    장면1 (11:00): 연사 4장 [흐림, 눈감음, 정상(베스트), 정상] + 0.5초 뒤 전혀 다른 디테일컷
    장면2 (11:20): 연사 3장 전부 흐림 -> review 1장 + rejected 2장, 단독 정상 1장
    장면3 (11:40): 단독 눈감음 1장 -> review
    """
    src = tmp_path_factory.mktemp("shoot")
    closed = make_eyes_closed(analyzer, portrait)
    t = T0
    plan = [
        ("IMG_0001.jpg", make_blurry(portrait, 3), 0.0),
        ("IMG_0002.jpg", shift(closed, 3), 0.1),
        ("IMG_0003.jpg", shift(portrait, 5), 0.1),
        ("IMG_0004.jpg", shift(portrait, 7), 0.1),
        ("IMG_0005.jpg", make_no_face(), 0.5),            # 시간은 가깝지만 화면이 달라 연사 아님
        ("IMG_0101.jpg", make_blurry(portrait, 3), 20 * 60),
        ("IMG_0102.jpg", make_blurry(shift(portrait, 2), 4), 0.1),
        ("IMG_0103.jpg", make_blurry(shift(portrait, 4), 5), 0.1),
        ("IMG_0104.jpg", portrait, 60),                    # 1분 뒤 단독 컷
        ("IMG_0201.jpg", closed, 20 * 60),
    ]
    for name, img, dt in plan:
        t = t + timedelta(seconds=dt)
        save_with_time(img, src / name, t)
    return src


# ------------------------------------------------------------ 단위

def test_capture_time_exif_with_subsec(tmp_path, portrait):
    p = tmp_path / "a.jpg"
    save_with_time(portrait, p, datetime(2026, 5, 2, 11, 0, 0, 250000))
    t, src = wo.capture_time(p)
    assert src == "exif"
    assert t == datetime(2026, 5, 2, 11, 0, 0, 250000)


def test_capture_time_falls_back_to_mtime(tmp_path, portrait):
    p = tmp_path / "b.png"
    Image.fromarray(portrait).save(p)
    _, src = wo.capture_time(p)
    assert src == "file_mtime"


def test_dhash_similar_vs_different(portrait):
    h = wo.dhash(portrait)
    assert wo.hamming(h, wo.dhash(shift(portrait, 5))) <= 20
    assert wo.hamming(h, wo.dhash(make_blurry(portrait, 3))) <= 20
    assert wo.hamming(h, wo.dhash(make_no_face())) > 20


def test_scene_split_by_gap():
    base = datetime(2026, 1, 1, 12, 0)
    offsets_min = [0, 1, 2, 10, 11, 30]
    photos = [wo.Photo(Path(f"{i}.jpg"), base + timedelta(minutes=m), "exif")
              for i, m in enumerate(offsets_min)]
    assert wo.assign_scenes(photos, 5) == 3
    assert [p.scene for p in photos] == [1, 1, 1, 2, 2, 3]


def test_scene_folder_name_sanitized():
    p = [wo.Photo(Path("a.jpg"), datetime(2026, 1, 1, 14, 2), "exif")]
    assert wo.scene_folder_name(1, p, ["본식/1부"]) == "01_본식_1부"
    assert wo.scene_folder_name(2, p, ["본식"]) == "02_1402-1402"


# ------------------------------------------------------------ 전체 흐름

def test_organize_dry_run(shoot):
    photos = wo.organize(shoot, shoot / "organized", ps.Settings(), dry_run=True)
    assert len(photos) == 10
    assert not (shoot / "organized").exists()

    by = {p.path.name: p for p in photos}
    assert {p.scene for p in photos} == {1, 2, 3}
    # 장면1 연사 4장 + 별도 디테일컷
    assert len({by[f"IMG_000{i}.jpg"].burst for i in range(1, 5)}) == 1
    assert by["IMG_0001.jpg"].burst_size == 4
    assert by["IMG_0005.jpg"].burst != by["IMG_0004.jpg"].burst
    # 장면2 연사 3장 + 단독
    assert by["IMG_0101.jpg"].burst_size == 3
    assert by["IMG_0104.jpg"].burst_size == 1


def test_organize_folders_and_report(shoot, tmp_path):
    out = tmp_path / "결과"
    rc = wo.main([str(shoot), "-o", str(out), "--scene-names", "신부대기실,본식,단체"])
    assert rc == 0

    def files(rel):
        d = out / rel
        return sorted(p.name for p in d.iterdir()) if d.exists() else []

    # 장면1: 정상 2장 중 더 나은 1장이 best, 다른 1장 burst, 흐림/눈감음 rejected
    best1 = files("01_신부대기실/best")
    assert "IMG_0005.jpg" in best1                       # 단독 디테일컷
    assert len([f for f in best1 if f in ("IMG_0003.jpg", "IMG_0004.jpg")]) == 1
    assert len(files("01_신부대기실/burst")) == 1
    assert files("01_신부대기실/rejected") == ["IMG_0001.jpg", "IMG_0002.jpg"]
    assert files("01_신부대기실/review") == []

    # 장면2: 연사 전체가 흐림 -> 가장 나은 1장 review (가장 덜 흐린 0101)
    assert files("02_본식/review") == ["IMG_0101.jpg"]
    assert files("02_본식/rejected") == ["IMG_0102.jpg", "IMG_0103.jpg"]
    assert files("02_본식/best") == ["IMG_0104.jpg"]

    # 장면3: 단독 눈감음 -> 버리지 않고 review
    assert files("03_단체/review") == ["IMG_0201.jpg"]

    # 기본은 복사 - 원본 유지
    assert len(list(shoot.glob("*.jpg"))) == 10

    with open(out / "report.csv", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 10
    assert all(r["time_source"] == "exif" for r in rows)
    assert [r["file"] for r in rows] == sorted(r["file"] for r in rows)  # 시간순


def test_organize_move_and_scene_count_warning(shoot, tmp_path, capsys):
    src = tmp_path / "src"
    shutil_copy = __import__("shutil").copytree
    shutil_copy(shoot, src)
    rc = wo.main([str(src), "--move", "--scene-names", "하나"])
    assert rc == 0
    assert list(src.glob("*.jpg")) == []
    assert (src / "organized" / "01_하나").is_dir()
    assert (src / "organized" / "02_1120-1121").is_dir()  # 이름 없는 장면은 시간대로
    assert "장면 이름 1개, 실제 장면 3개" in capsys.readouterr().out


def test_organize_empty_and_missing(tmp_path):
    assert wo.organize(tmp_path, tmp_path / "o", ps.Settings()) == []
    assert wo.main([str(tmp_path / "없음")]) == 1
