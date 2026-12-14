"""신제품 기획 — 시장 데이터 분석과 상품기획 보고서 앱 (Streamlit)."""
import streamlit as st

import market_page

st.set_page_config(page_title="신제품 기획 · 시장 분석", page_icon="📈", layout="wide")
market_page.render()
