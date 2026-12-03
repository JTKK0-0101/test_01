# 해안공학 SCI 논문 Figure 스타일 조사 보고서

작성일: 2026-12-03 · 재현 스크립트: `research/scripts/` · 원자료: `research/data/`

## 요약

- **조사 규모**: 고유 논문 **1,155편**(2019–2026)을 조사했다.
  - 서지 메타데이터: 해안·해양공학 SCI(E) 15개 저널의 632편
  - 전문(full text) 분석: 오픈액세스 534편, figure **4,996개**의 캡션
  - 이미지 정량 분석: 199편, figure **2,113장**
- **가장 흔한 figure 유형**(해당 유형을 포함한 논문 비율): 연구지역 지도 70%, 변수 관계·민감도 60%, 시계열 54%, 모식도·실험 배치도 49%, 모델 검증(관측 vs 계산) 46%, 공간분포 contour 44%, 통계·극치 43%.
- **논문당 figure 수**는 중앙값 9개(IQR 6–12)다. Copernicus 저널 figure의 **68%가 2단(full width)** 이다.
- **컬러맵**: 컬러맵이 쓰인 figure 가운데 **무지개 계열(jet/turbo/rainbow)이 약 30%** 로 여전히 흔하다. viridis 같은 지각 균일 컬러맵은 7% 정도다. 차이값에는 발산형(RdBu 계열, 29%)이 표준적으로 쓰인다.
- **선 그래프 색**: 판별 가능한 그림 중에서는 "빨강·파랑·검정 순색"(MATLAB/Origin 스타일)이 가장 많았다. 캡션에 나온 색 단어도 red 18%, blue 17%, black 14% 순이다.
- 위 결과를 바탕으로 프로그램 기본값과 유형별 템플릿을 `style_guide.md`에 정리했다.

---

## 1. 조사 방법

### 1.1 자료원과 수집 단계

| 단계 | 자료원 | 대상 | 결과 |
|---|---|---|---|
| ① 서지 메타데이터 | OpenAlex API | 아래 15개 저널, 2019–2026, 해안 키워드 검색, 피인용 순 | 632편 |
| ② 전문·캡션 | Copernicus XML (NHESS, Ocean Science, ESurf) | 해안 키워드 + 관련성 필터 | 217편 |
| ② 전문·캡션 | Europe PMC 오픈액세스 JATS XML (Sci. Rep., Nat. Commun., PLoS ONE 등) | 제목 키워드 + 관련성 필터 | 317편 |
| ③ 캡션 분류 | 규칙 기반 분류기(25개 유형, 다중 라벨) | 4,996개 캡션 | 유형 빈도, 패널 수, 표기 관례 |
| ④ 이미지 정량 분석 | Copernicus figure 이미지 | 무작위 200편 | 2,113장의 크기·색·컬러맵·팔레트 |
| ⑤ 육안 검토 | 유형별 접촉 인화지 | 약 80장 | 정성적 스타일 특징 |

**메타데이터 대상 저널**:
- Coastal Engineering (90편)
- Coastal Engineering Journal (60)
- J. Waterway, Port, Coastal & Ocean Eng. (60)
- JGR: Oceans (50)
- Estuarine, Coastal and Shelf Science (50)
- Marine Geology (40)
- Applied Ocean Research (40)
- Journal of Coastal Research (40)
- NHESS (35)
- Ocean Engineering (34)
- Frontiers in Marine Science (30)
- Ocean Modelling (30)
- Continental Shelf Research (30)
- J. Marine Science and Engineering (23)
- Geomorphology (20)

### 1.2 관련성 필터
- 해안 관련 용어가 2개 이상 있어야 한다. 예: beach, shoreline, storm surge, breakwater
- 물리·공학 용어도 2개 이상 있어야 한다. 예: wave, sediment, hydrodynamic, inundation
- 생물·화학·의학 중심 논문은 제외했다. 예: microbial, fish, plankton, contaminant
- Europe PMC 후보 445편 중 317편, Copernicus 후보 220편 중 217편이 남았다.

### 1.3 한계 (해석 시 주의)
1. **유료 저널의 figure 이미지는 분석하지 못했다.** 대상은 Coastal Engineering, Ocean Engineering(Elsevier), ASCE 같은 저널이다. 이 저널들은 메타데이터(주제·연도) 분석에만 쓰였다. 이미지 정량 분석은 Copernicus 저널로 한정된다. 그래서 컬러맵·팔레트 통계에는 지구과학 성향이 반영되어 있다.
2. **MDPI(JMSE)와 Europe PMC 이미지 서버는 자동 접근을 차단한다.** Europe PMC 논문은 캡션만 분석했다.
3. **캡션 분류기는 규칙(정규식) 기반이다.** 무작위 40개 표본을 육안으로 확인했을 때 주 유형(primary) 정확도는 약 70%였다. 다만 본 보고서의 핵심 지표인 "유형 포함 논문 비율"은 다중 라벨 기반이라 주 유형 오분류의 영향을 덜 받는다.
4. **패널 수는 캡션에 (a), (b)가 언급된 경우만 센 하한값**이다.
5. **컬러맵 판별은 픽셀 색을 기준 컬러맵 LUT와 최근접 매칭한 결과**다. 표본 육안 검증 결과는 다음과 같다.
   - jet: 3/3 정확
   - 발산형: 2/3 정확
   - cmocean: 신뢰도가 낮아 통계에서 제외하고 재분류했다.
6. **메타데이터 표본은 피인용 순 정렬이라 2019–2021년 논문이 많다.** 반대로 전문 표본은 2024–2026년 논문이 많다(352/534). 두 표본을 합쳐 기간 균형을 맞췄다.

---

## 2. 결과

### 2.1 Figure 유형 빈도

![figure types](figures/fig1_figure_types.png)

| 순위 | 유형 | 포함 논문 비율 | 전체 figure 중 비율(다중 라벨) |
|---|---|---|---|
| 1 | 연구지역/위치도 | 70.2% | 14.0% |
| 2 | 변수 관계(x–y)/민감도 | 59.6% | 15.6% |
| 3 | 시계열 | 53.7% | 16.0% |
| 4 | 모식도/실험 배치도 | 48.9% | 9.1% |
| 5 | 모델 검증(관측 vs 계산) | 45.7% | 11.0% |
| 6 | 공간분포(contour/색상장) | 44.2% | 10.3% |
| 7 | 통계분포/극치(재현기간 등) | 43.4% | 11.6% |
| 8 | 막대/성능비교 | 39.1% | 8.2% |
| 9 | 수심/지형도 | 35.8% | 7.3% |
| 10 | 사진(현장·실험·위성) | 34.3% | 8.5% |
| 11 | 단면/횡단면 | 32.6% | 9.4% |
| 12 | 미래전망/시나리오(SLR 등) | 28.7% | 8.4% |
| 13 | 흐름도/프레임워크 | 28.3% | 3.7% |
| 14 | 벡터/유속장 | 26.0% | 4.9% |
| 15 | 해안선 변화 | 20.8% | 6.6% |
| 16 | 지형변화(침식/퇴적) | 19.3% | 4.7% |
| 17 | 계산격자/모델영역 | 16.7% | 2.3% |
| 18 | 위험/취약성 지도 | 16.7% | 4.0% |
| 19 | 산점도(1:1선) | 11.8% | 2.2% |
| 20 | 스펙트럼/주파수 | 11.4% | 2.0% |
| 21 | 파형/수면변위·압력·월파 | 10.1% | 2.8% |
| 22 | 3D 시각화 | 6.6% | 1.2% |
| 23 | 파향/풍향 장미도 | 6.2% | 0.9% |
| 24 | 히트맵/행렬 | 4.7% | 0.6% |
| 25 | 시공간도(Hovmöller/timestack) | 1.5% | 0.3% |

**해석**: 해안공학 논문의 전형적인 figure 흐름은 다음과 같다.

> **연구지역 지도 → (실험 배치도 / 계산격자) → 모델 검증 → 공간분포·시계열 결과 → 변수 관계·민감도 → 통계·전망**

프로그램은 이 흐름의 상위 8개 유형을 1차 범위로 삼는다.

### 2.2 레이아웃과 패널

![panels and colours](figures/fig2_panels_colours.png)

- **논문당 figure 수**: 평균 9.4개, 중앙값 9개
- **다중 패널 figure**: 캡션 기준 최소 45%
  - 2패널 16%, 3패널 9%, 4패널 8.5%, 6패널 4%
  - 육안 검토에서는 대부분이 다중 패널이었다.
- **2단(full width) 배치**: Copernicus 기준 68%
  - 이미지 종횡비(가로/세로) 중앙값은 2단 그림 1.54, 1단 그림 1.23이다.
- **패널 라벨**: "(a)"를 패널 **좌상단 안쪽**에 두는 형식이 가장 흔했다. Nature 계열은 굵은 소문자 "a"를 쓴다.
- **캡션 길이**: 중앙값 50단어(IQR 27–85)

### 2.3 색 사용

![colormaps and palettes](figures/fig3_colormaps_palettes.png)

- **흑백(그레이스케일) figure**는 9.5%에 불과하다. 해안공학 figure는 대부분 컬러다.
- **컬러맵 figure**(연속 색상장이 있는 그림)는 이미지의 20.4%(431장)였다. 구성은 다음과 같다.
  - **발산형 RdBu/coolwarm 29%**: 차이, 이상값, 침식·퇴적
  - **jet 27%**: turbo·rainbow를 더하면 무지개 계열 약 30%
  - **단색 순차형(Blues 등) 19%**
  - viridis 6.5%, Spectral 6%, MATLAB parula 6%
- 공간분포·벡터장·위험지도에서는 jet가 가장 흔했다. 이는 HESS 논문 조사(Stoelzle & Stein, 2021: 16–24%)와 비슷한 수준이다. 색각이상 접근성 측면에서 개선의 여지가 크다.
- **선·산점도 팔레트**: 컬러 비율이 낮은 그림 1,244장을 분석했다.
  - **순색 RGB(빨강·파랑·초록·자홍)가 23%** 로 가장 많았다. MATLAB(구버전), Origin, Excel 수동 지정에서 흔한 방식이다.
  - matplotlib 기본(tab10) 7.5%, MATLAB 기본 5.8%, Excel 2.6%
  - 62%는 판별 불가였다. 사용자 지정 색이거나 선이 얇은 경우다.
- **캡션의 색 단어**: red 17.8%, blue 16.6%, black 14.2%, green 8.5%, grey 6.8% 순이다. 이는 **관측 = 검정, 모델 = 빨강/파랑**이라는 관례와 일치한다.
- **캡션의 표기 요소**: 마커 언급 24%, 선 색 설명 19%, 관측소 15.9%, 불확실성 음영/오차막대 10%, 점선 9%

### 2.4 육안 검토로 확인한 유형별 스타일 특징 (약 80장)

| 유형 | 관찰된 전형적 스타일 |
|---|---|
| 모델 검증 | 관측소별 소패널 격자(2×3). 관측은 빨강 또는 검정 실선, 모델은 파랑·검정 점선. 산점도에는 1:1선과 지표 텍스트(MAE, CC, RMSE). [관측 / 모델 / 차이] 3패널 지도. Taylor/Target diagram. 오차 히스토그램 |
| 시계열 | sharex 세로 적층 패널. 오차막대와 마커. 관측은 막대, 모델은 선, 불확실성 음영. 이중 y축은 축 색을 선 색과 일치 |
| 공간분포 | 육지는 회색 마스킹. 오른쪽 세로 컬러바(라벨과 단위). 위·경도 눈금(°N/°W). 음영기복 배경. 침수 범위는 해안선 윤곽 위에 표시 |
| 연구지역 지도 | 광역 inset과 확대 사각형. 방위표와 축척 막대. 관측소 마커와 라벨. 위성영상 배경도 흔함 |
| 단면 | 거리(x)–고도(z) 선 그래프. 초기·최종·모델을 선 종류와 색으로 구분. 구간 경계는 세로 점선 |
| 통계 | 재현기간 박스플롯(관측소별), CDF 밴드, 확률밀도 히스토그램(반투명 채움) |
| 벡터장 | 솎아낸 화살표 + 기준 화살표. 바람장은 이산 컬러맵(jet 계열) + 등압선 |

### 2.5 출판사 figure 규정 (프로그램 프리셋 근거)

| 출판사/저널 | 폭 | 해상도 | 글자 | 출처 |
|---|---|---|---|---|
| Elsevier (Coastal Eng., Ocean Eng. 등) | 90 / 140 / 190 mm | 300 dpi(사진), 500 dpi(혼합), 1000 dpi(선화) | 약 7 pt, 첨자 ≥ 6 pt | Elsevier artwork sizing / FAQ |
| Taylor & Francis (Coastal Eng. J.) | 저널 페이지에 맞춤 | ≥ 300 dpi | — | T&F artwork guide |
| AGU (JGR: Oceans) | 템플릿 기준 full width 41 pc | — | — | AGU 템플릿 *(공식 수치 미확인)* |
| ASCE (JWPCOE) | — | — | — | *(이 세션에서 공식 문서 접근 불가, 확인 필요)* |
| MDPI (JMSE) | 제한 없음 | — | — | *(공식 문서 확인 필요)* |
| Copernicus (NHESS 등) | 1단 / 2단 | — | — | 2단 비율은 본 조사에서 실측 |

---

## 3. 프로그램 설계에 주는 시사점

1. **1차 MVP 템플릿 8종**(빈도와 해안공학 특이성 기준):
   1. 연구지역 지도(inset, 축척, 방위)
   2. 시계열 적층 패널
   3. 모델 검증 세트(시계열 비교, 1:1 산점도와 지표, Taylor)
   4. 공간분포 contour(육지 마스킹, 컬러바)
   5. 벡터장
   6. 해빈 단면과 지형변화
   7. 극치 재현기간 그래프
   8. x–y 변수관계(실험 케이스 마커)
2. **저널 프리셋**: `elsevier`, `asce`, `agu`, `copernicus`, `tandf`, `mdpi`, `nature`. 폭(mm), 글꼴, 글자 크기, dpi, 패널 라벨 형식을 자동으로 맞춘다.
3. **현재 관행과 권장 사항이 다른 지점은 프로그램이 개선해 줄 수 있다.**
   - jet를 많이 쓰는 관행 → 기본값을 viridis/cmocean으로 하고, jet는 선택 옵션으로 둔다.
   - 순색 RGB → 색각이상을 고려한 Okabe–Ito 팔레트로 바꾸되, "관측 = 검정"은 유지한다.
   - 캡션에서 선 색을 설명하는 비율이 19% → 그림 안 범례를 자동 배치한다.
4. **자동 계산 기능**: 모델 검증 지표(RMSE, Bias, R, SI, Willmott skill)를 자동으로 계산해 표시한다. 같은 방식으로 극치분포 적합(GEV, Gumbel)과 신뢰구간도 지원한다.

## 4. 원자료와 재현 방법

```
research/
├── scripts/
│   ├── 01_collect_metadata.py   # OpenAlex 서지 수집
│   ├── 02_collect_captions.py   # Copernicus / Europe PMC 전문 XML에서 figure 캡션 추출
│   ├── 02b_relevance_filter.py  # 해안공학 관련성 필터
│   ├── 03_classify_captions.py  # 25개 유형 분류, 패널 수, 표기 단서
│   ├── 04_image_analysis.py     # 이미지 크기, 색, 컬러맵, 팔레트 분석
│   └── 05_summarize.py          # 통계 집계와 차트
├── data/
│   ├── papers_metadata.csv      # 632편 서지(저널, 연도, 피인용, 초록)
│   ├── fulltext_papers.csv      # 665편 전문 후보(relevant 열 = 534편 사용)
│   ├── figure_captions.csv      # 4,996개 캡션과 이미지 URL
│   ├── figure_classified.csv    # 유형 라벨과 스타일 단서
│   ├── figure_image_metrics.csv # 2,113장 이미지 지표
│   ├── summary_figure_types.csv
│   └── summary_stats.json
└── report/
    ├── survey_report.md (본 문서)
    ├── style_guide.md           # 프로그램 기본값과 템플릿 사양
    └── figures/
```

재실행 순서: `pip install requests pandas matplotlib cmocean pillow` 후 01 → 02 → 02b → 03 → 04 → 05

## 참고문헌·출처
- Elsevier, Artwork sizing: https://www.elsevier.com/about/policies-and-standards/author/artwork-and-media-instructions/artwork-sizing
- Elsevier, Artwork FAQ: https://www-prod.elsevier.com/about/policies-and-standards/author/artwork-and-media-instructions/artwork-faq
- Taylor & Francis, Submitting electronic artwork: https://authorservices.taylorandfrancis.com/publishing-your-research/making-your-submission/submit-electronic-artwork/
- AGU, Graphic requirements: https://agu.org/Publish-with-AGU/Publish/Author-Resources/Graphic-Requirements
- Stoelzle, M. & Stein, L. (2021). Rainbow color map distorts and misleads research in hydrology. HESS 25, 4549–4565. https://hess.copernicus.org/articles/25/4549/2021/
- Crameri, F., Shephard, G. E., & Heron, P. J. (2020). The misuse of colour in science communication. Nat. Commun. 11, 5444. https://www.nature.com/articles/s41467-020-19160-7
- 자료원: OpenAlex (https://openalex.org), Europe PMC (https://europepmc.org), Copernicus Publications
