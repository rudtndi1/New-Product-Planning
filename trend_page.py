"""지금 뜨는 건자재 품목 화면."""
import datetime

import streamlit as st

import trend_core

CSS = """
<style>
.block-container {max-width: 1120px; padding-top: 3.4rem;}
.md-head {border-bottom: 2px solid #111; padding-bottom: .8rem; margin-bottom: 1.2rem;}
.md-kicker {font: 700 .74rem/1 sans-serif; letter-spacing: .16em; color: #6D4AFF;}
.md-title {font: 800 2.1rem/1.25 sans-serif; letter-spacing: -.02em; margin: .5rem 0 .4rem;}
.md-sub {color: #555; font-size: .95rem;}
.md-key {font: 0.82rem/1 sans-serif; color: #666; margin-top: .5rem;}
</style>
"""


def _header(end):
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(
        "<div class='md-head'>"
        "<div class='md-kicker'>NAVER API HUB · SEARCH TREND</div>"
        "<div class='md-title'>지금 뜨는 건자재 품목</div>"
        f"<div class='md-sub'>기준일 {end} 까지 · 품목 {len(trend_core.ITEMS)}개 · "
        "검색 비율의 7일·28일 변화와 작년 같은 기간 비교</div>"
        "</div>", unsafe_allow_html=True)


def _number(value, suffix='%'):
    if value is None:
        return '자료 없음'
    return f'{value:+.1f}{suffix}'


def _table(ranked):
    display = [{
        '순위': index + 1,
        '품목': row['품목'],
        '7일 증감률': _number(row['7일 증감률(%)']),
        '28일 증감률': _number(row['28일 증감률(%)']),
        '작년 7일 대비': _number(row['작년 7일 대비(%)']),
        '작년 28일 대비': _number(row['작년 28일 대비(%)']),
    } for index, row in enumerate(ranked)]
    st.dataframe(display, hide_index=True, width='stretch')


def _chart(ranked, field, label):
    data = {row['품목']: round(row[field], 1) for row in ranked if row[field] is not None}
    if not data:
        return
    st.caption(label)
    st.bar_chart(data, height=280, color='#6D4AFF')


def render():
    end = datetime.date.today() - datetime.timedelta(days=1)
    _header(end)
    try:
        series, _, failed = trend_core.fetch()
    except trend_core.HubError as exc:
        st.error(f'검색 트렌드 호출에 실패했습니다. {exc}')
        key_id, key_secret = trend_core.keys()
        st.markdown(
            '- 요청: `POST ' + trend_core.HUB_URL + '`\n'
            f'- 키 설정: `HUB_KEY_ID` {"있음" if key_id else "없음"} · '
            f'`HUB_KEY_SECRET` {"있음" if key_secret else "없음"}\n'
            '- 401 이면 API HUB 콘솔에서 앱의 「검색 트렌드」 API 이용 신청과 키 상태를 확인하세요.\n'
            '- 키는 `.env` 또는 앱 환경변수에만 두고, 화면·로그·저장소에는 남기지 않습니다.')
        return
    if failed:
        st.warning('일부 묶음이 실패했습니다: ' + ' / '.join(failed))
    ranked = trend_core.rows(series, end)
    if not any(row['7일 증감률(%)'] is not None for row in ranked):
        st.warning('증감률을 계산할 만큼 자료가 모이지 않았습니다.')
        return
    _table(ranked)
    left, right = st.columns(2, gap='large')
    with left:
        _chart(ranked, '7일 증감률(%)', '최근 7일 증감률 (많이 오른 순)')
    with right:
        _chart(ranked, '28일 증감률(%)', '최근 28일 증감률')
    left2, right2 = st.columns(2, gap='large')
    with left2:
        _chart(ranked, '작년 7일 대비(%)', '작년 같은 7일 대비')
    with right2:
        _chart(ranked, '작년 28일 대비(%)', '작년 같은 28일 대비')
    st.caption(f'기준일 {end} · 네이버 API HUB 검색 트렌드 · 검색 비율은 요청 안에서 정규화되므로 '
               '증감률만 비교합니다. 검색량 자체의 절대값이 아닙니다.')
