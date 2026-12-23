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

## 웨딩 사진 정리기 (`wedding_organizer.py`) - 장면 분류 + 연사 묶기 + 베스트컷

촬영 시간으로 **장면**을 나누고, 연속 촬영된 비슷한 사진을 **연사**로 묶은 뒤,
연사마다 눈 감음·초점 점수가 가장 좋은 **베스트컷 1장**을 골라줍니다.

```bash
# 1) 먼저 장면이 몇 개로 나뉘는지 미리 보기 (파일은 그대로)
python wedding_organizer.py 사진폴더 --dry-run

# 2) 장면 이름을 붙여서 정리
python wedding_organizer.py 사진폴더 -o 결과 --scene-names 신부대기실,입장,본식,단체,하객
```

### 결과 폴더
```
결과/
  01_신부대기실/
     best/      연사 대표컷 + 문제없는 단독 사진  ← 여기부터 보면 됨
     burst/     연사에서 대표가 아닌 나머지 정상 컷
     review/    연사 전체가 흐림/눈감음 → 다시 못 찍는 순간일 수 있으니 직접 확인
     rejected/  대표보다 못한 흐림/눈감음 컷
  02_입장/ ...
  report.csv    촬영시각, 장면, 연사번호, 판정, 점수
```
- 한 장도 지우지 않습니다. 기본은 복사이고, `--move` 를 주면 이동합니다.
- 연사 안의 모든 컷이 흐리거나 눈을 감았어도 그중 가장 나은 1장은 `review/` 에 남깁니다.

### 조정 옵션
| 옵션 | 기본 | 설명 |
|---|---|---|
| `--scene-gap` | 5 | 촬영 간격이 이 시간(분)보다 길면 새 장면 |
| `--scene-names` | 없음 | 장면 이름을 순서대로 (없으면 `01_1402-1435` 처럼 시간으로) |
| `--burst-gap` | 1.5 | 이 시간(초) 이내로 이어 찍은 사진을 연사 후보로 |
| `--burst-similarity` | 20 | 연사 판정 화면 차이 허용치 0~64 (클수록 관대) |

장면 수가 생각과 다르면 `--dry-run` 으로 보면서 `--scene-gap` 을 조정하세요
(장면이 너무 잘게 나뉘면 값을 키우고, 합쳐지면 줄이기).

## 윈도우 프로그램(.exe)

파이썬 설치 없이 쓰려면 `WeddingPhotoOrganizer.exe` 를 받으세요.
GitHub 저장소의 **Actions → Build Windows exe → 최근 성공한 실행 → Artifacts** 에서 내려받을 수 있습니다(GitHub 로그인 필요).

- 더블클릭하면 창이 열립니다: 사진 폴더 선택 → (장면 이름 입력) → **미리보기** 로 장면 확인 → **정리 시작**
- 처음 실행할 때 압축을 푸느라 10~30초 정도 걸릴 수 있습니다.
- 윈도우 보안 경고(SmartScreen)가 뜨면 "추가 정보 → 실행" 을 누르세요 (서명되지 않은 프로그램이라 뜨는 경고).
- 명령줄로도 쓸 수 있습니다: `WeddingPhotoOrganizer.exe 사진폴더 --scene-names 신부대기실,입장,본식`

### 테스트
```bash
python -m pytest tests -q
```
