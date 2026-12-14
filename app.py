"""지금 뜨는 건자재 품목 — 네이버 API HUB 검색 트렌드 화면."""
import streamlit as st

import trend_page

st.set_page_config(page_title='지금 뜨는 건자재 품목', page_icon='📈', layout='wide')
trend_page.render()
