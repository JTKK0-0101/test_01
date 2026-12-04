# coastfig — 해안공학 논문 Figure 생성 프로그램

해안공학 SCI 논문 1,155편 조사(`research/`)를 근거로 만든 Python 라이브러리 + 명령줄 도구.
저널 규격(폭·글꼴·dpi·패널 라벨)을 자동으로 맞추고, 해안공학에서 가장 많이 쓰이는 8종 figure를 템플릿으로 제공한다.

- 조사 보고서: [research/report/survey_report.md](research/report/survey_report.md)
- 스타일 가이드: [research/report/style_guide.md](research/report/style_guide.md)
- UI 설계 명세: [docs/ui_spec.md](docs/ui_spec.md)

## 설치

```bash
pip install -e .            # numpy, matplotlib, scipy
pip install cmocean         # (권장) 해양학용 지각균일 컬러맵
```

## 빠른 시작 (Python)

```python
import coastfig as cf

cf.use("elsevier")                                   # 저널 프리셋 적용
fig, ax = cf.figure("single")                        # 폭 90 mm (single / onehalf / double / 숫자 mm)
stats = cf.scatter_1to1(ax, obs, model, label="$H_s$", unit="m")   # 1:1 + RMSE/Bias/R/SI/N 자동 표시
cf.savefig(fig, "fig5.pdf")                          # 벡터 PDF (래스터는 kind= 'photo' 300 / 'combo' 500 / 'line' 1000 dpi)
print(stats)                                         # {'RMSE': .., 'Bias': .., 'R': .., 'SI': .., 'd': .., 'NSE': ..}
```

여러 패널: `fig, axs = cf.figure("double", nrows=2, ncols=2)` → 그린 뒤 `cf.panel_labels(axs)` 로 (a)(b)(c)(d) 자동 부착
(Nature 프리셋은 굵은 **a, b** 형식).

## 템플릿 8종 (조사 빈도순)

| # | 함수 | 용도 (포함 논문 비율) | 예시 |
|---|---|---|---|
| T1 | `study_area_map` | 연구지역·수심도 + 관측소, inset, 축척, 방위 (70%) | ![](docs/gallery/T1_study_area.png) |
| T2 | `stacked_timeseries` | 풍속/Hs/Tp/수위 적층 시계열, 폭풍 구간 음영, 불확실성 밴드 (54%) | ![](docs/gallery/T2_time_series.png) |
| T3 | `station_comparison`, `scatter_1to1`, `taylor_diagram` | 모델 검증: 관측소별 비교, 1:1 산점도+지표, Taylor (46%) | ![](docs/gallery/T3a_station_comparison.png) ![](docs/gallery/T3b_scatter_taylor.png) |
| T4 | `contour_field` | Hs·침수심 등 공간분포, 차이값은 0 중심 발산형 (44%) | ![](docs/gallery/T4_contour_field.png) |
| T5 | `vector_field` | 유속장(솎아낸 화살표 + 기준 화살표 + 유속 배경) (26%) | ![](docs/gallery/T5_vector_field.png) |
| T6 | `beach_profile` | 해빈 단면(초기/관측/모델) + 침식·퇴적 Δz (33%) | ![](docs/gallery/T6_beach_profile.png) |
| T7 | `return_period_plot` | 연최대값 GEV/Gumbel 적합 + 95% 신뢰구간 (43%) | ![](docs/gallery/T7_return_period.png) |
| T8 | `parametric_xy` | 실험 케이스별 마커 + 경험식 (월파량 등) (60%) | ![](docs/gallery/T8_parametric.png) |

전체 예제 코드: [examples/gallery.py](examples/gallery.py) — `python examples/gallery.py --journal elsevier`

## 저널 프리셋

`coastfig presets` 로 확인. `elsevier`(Coastal Eng., Ocean Eng., ECSS …), `asce`, `agu`, `copernicus`, `tandf`(Coastal Eng. J.),
`mdpi`(JMSE), `nature`(Sci. Rep., Nat. Commun.). Elsevier·Nature 이외 값은 **(verify)** 표시 — 투고 전 저널 Guide for Authors로 확인.

## 명령줄(CSV에서 바로)

```bash
coastfig timeseries data.csv --time time --cols "Hs_obs:obs,SWAN,WW3" --ylabel "Hs (m)" -o fig.pdf --width double
coastfig scatter data.csv --obs Hs_obs --model SWAN --label "H_s" --unit m -o scatter.pdf
coastfig return-period amax.csv --col water_level --dist gev -o rp.pdf
```

## 기본 디자인 원칙 (조사 결과 반영)
- 관측 = **검정**, 모델 = 색약 친화 Okabe–Ito 팔레트 (조사 논문은 순색 RGB가 다수)
- 연속값 = viridis/cmocean, 차이값 = RdBu/balance (조사 논문 컬러맵의 ~30%가 jet — 필요하면 `cmap="jet"` 로 지정 가능)
- 글자 7–8 pt, 축선 0.6 pt, 범례는 그림 안에 배치, 단위는 `Hs (m)` 형식

## 테스트

```bash
pip install pytest && python -m pytest -q tests
```
