# Coastal-engineering figure survey (Phase 1)

해안공학 SCI 논문 figure 스타일 조사 — figure 생성 프로그램 개발의 근거 자료.

- 조사 보고서: [report/survey_report.md](report/survey_report.md)
- 프로그램 스타일 가이드(기본값·템플릿 사양): [report/style_guide.md](report/style_guide.md)
- 데이터베이스(Excel): [data/coastal_figure_survey_db.xlsx](data/coastal_figure_survey_db.xlsx)

규모: 고유 논문 1,155편 (메타데이터 632편 + 오픈액세스 전문 534편), figure 캡션 4,996개, figure 이미지 2,113장 정량분석.

재현: `pip install requests pandas matplotlib cmocean pillow openpyxl` 후 `scripts/` 의 01 → 02 → 02b → 03 → 04 → 05 순서로 실행
(OpenAlex, Europe PMC, Copernicus 접근 필요).
