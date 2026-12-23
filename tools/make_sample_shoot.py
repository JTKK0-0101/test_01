#!/usr/bin/env python3
"""빌드 검증용 가상 촬영 폴더 만들기: python tools/make_sample_shoot.py 출력폴더"""
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import photo_sorter as ps  # noqa: E402
from test_photo_sorter import make_blurry, make_eyes_closed, make_no_face  # noqa: E402
from test_wedding_organizer import save_with_time, shift  # noqa: E402


def main(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    portrait = ps.load_image_rgb(ROOT / "tests" / "data" / "portrait.jpg")
    with ps.PhotoAnalyzer() as a:
        closed = make_eyes_closed(a, portrait)
    t = datetime(2026, 5, 2, 11, 0, 0)
    plan = [
        ("IMG_0001.jpg", make_blurry(portrait, 3), 0.0),
        ("IMG_0002.jpg", shift(closed, 3), 0.1),
        ("IMG_0003.jpg", shift(portrait, 5), 0.1),
        ("IMG_0004.jpg", shift(portrait, 7), 0.1),
        ("IMG_0005.jpg", make_no_face(), 0.5),
        ("IMG_0101.jpg", make_blurry(portrait, 3), 20 * 60),
        ("IMG_0102.jpg", make_blurry(shift(portrait, 2), 4), 0.1),
        ("IMG_0104.jpg", portrait, 60),
        ("IMG_0201.jpg", closed, 20 * 60),
    ]
    for name, img, dt in plan:
        t += timedelta(seconds=dt)
        save_with_time(img, out / name, t)
    print(f"{len(plan)}장 생성: {out}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
