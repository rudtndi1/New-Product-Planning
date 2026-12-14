# New-Product-Planning

건자재 MD 상품기획 앱입니다. 시장 데이터를 내려받아 표본을 고르고, CLOVA Studio 로 분석해 Markdown 기획 보고서를 만듭니다.

## 실행

```bash
pip install -r requirements.txt
export DATA_KEY=...   # 시장 데이터 API 키
export AI_KEY=...     # CLOVA Studio API 키
streamlit run app.py
```

## 구조

- `app.py` — Streamlit 진입점
- `market_page.py` — 화면(워크플로우·설정 폼·결과·보관함)
- `analysis_core.py` — 데이터 내려받기, AI 호출, 보고서 작성
- `analysis_data.py` — CSV 해석, 글자 수 표본 추출, 가격 처리

보고서와 원본 CSV 는 `data/outputs/` 에 저장합니다. 컨테이너에서는 `/workspace/data` 에 연결됩니다.
키는 코드에 넣지 않고 환경변수로만 넣습니다.
