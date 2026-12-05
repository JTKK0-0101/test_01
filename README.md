# test_01
enter(hello world)

## 사진 자동 분류기 (`photo_sorter.py`)

사진 폴더를 검사해서 **눈 감은 사진**과 **초점 나간(흐린) 사진**을 자동으로 골라 폴더별로 나눠줍니다.

### 설치
```bash
pip install -r requirements.txt
```
- 처음 실행할 때 얼굴 인식 모델(`models/face_landmarker.task`, 약 3.7MB)을 자동으로 내려받습니다.
- Linux 서버(화면 없는 환경)에서 `libEGL.so.1` 오류가 나면: `sudo apt-get install -y libegl1 libgles2`

### 사용법
```bash
python photo_sorter.py 사진폴더                    # 사진폴더/sorted 에 복사해서 분류
python photo_sorter.py 사진폴더 -o 결과폴더 --move  # 복사 대신 이동
python photo_sorter.py 사진폴더 -r                 # 하위 폴더까지 검사
python photo_sorter.py 사진폴더 --dry-run          # 파일은 그대로 두고 판정만 출력
```

### 결과
| 폴더 | 의미 |
|---|---|
| `blurry/` | 초점이 나간 사진 (가장 먼저 판정) |
| `eyes_closed/` | 한 명이라도 두 눈을 감은 사진 |
| `good/` | 정상 사진 |
| `no_face/` | 얼굴이 없는 선명한 사진 |
| `error/` | 열 수 없는 파일 |
| `report.csv` | 사진별 선명도·눈 감음 점수 (기준값 조정용) |

### 판정 방법
- **눈 감음**: MediaPipe Face Landmarker 의 `eyeBlink` 점수(0~1)와 눈 랜드마크로 계산한 EAR(눈 세로/가로 비율)을 함께 사용. 눈마다 `blink ≥ 0.5` 또는 `EAR ≤ 0.15` 이면 감은 것으로 보고, 두 눈 모두 감겨야 '눈 감음'(윙크·오검출 방지).
- **초점**: 얼굴 영역의 라플라시안 분산(선명도). 얼굴이 여러 명이면 가장 선명한 얼굴 기준이라, 배경만 흐린 인물 사진(아웃포커스)은 흐림으로 분류되지 않습니다. 얼굴이 없으면 사진 전체로 판단합니다.

### 기준값 조정
결과가 마음에 들지 않으면 `report.csv` 수치를 보고 조정하세요.
- 흐림을 너무 많이 잡으면 → `--blur-threshold 30` (기본 50, 낮출수록 관대)
- 눈 감음을 너무 많이 잡으면 → `--blink-threshold 0.6 --ear-threshold 0.12`
- 배경의 작은 사람 때문에 오분류되면 → `--min-face-ratio 0.05`

### 테스트
```bash
python -m pytest tests -q
```
