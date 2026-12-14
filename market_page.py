"""
시장 분석 탭 — 건자재 MD 상품기획 보고서 (KoreaConnect 원본 + CLOVA Studio)

화면은 원본 MD Studio 웹 작업공간의 배치·색을 따른다.
흐름: 시장 데이터 내려받기 → 품목 필터·표본 추출 → AI 분석 → Markdown 보고서 저장
필요한 키: 환경변수 DATA_KEY, AI_KEY (앱에는 onpod app env set 으로 넣는다)
"""
import os
from datetime import datetime
from pathlib import Path

import streamlit as st

from analysis_core import DEFAULT_MARGIN, DEFAULT_PURPOSE, MODEL, run_analysis

BASE_DIR = Path(__file__).resolve().parent
OUT_DIR = BASE_DIR / "data" / "outputs"

# 표본 한도 — 서버 API 허용 범위
MIN_LIMIT, MAX_LIMIT = 1000, 60000

K_ITEM, K_PURPOSE, K_COST, K_MARGIN, K_LIMIT, K_VER = (
    "market_item", "market_purpose", "market_cost", "market_margin",
    "market_limit", "market_form_ver")

CSS = """
<style>
.md-head{display:flex;justify-content:space-between;align-items:flex-start;gap:16px;margin-bottom:6px}
.md-eyebrow{color:#7C5CFC;font-weight:700;letter-spacing:.16em;font-size:10.5px;margin:0}
.md-h1{font-size:31px;font-weight:800;color:#171322;margin:4px 0 6px;letter-spacing:-.02em;line-height:1.15}
.md-sub{color:#6F6A80;font-size:13.5px;margin:0}
.md-date{border:1px solid #ECE7F7;border-radius:9px;padding:7px 13px;color:#4B4560;font-size:12.5px;white-space:nowrap;background:#fff}
.md-hero{display:flex;align-items:center;justify-content:space-between;gap:20px;overflow:hidden;
  border-radius:18px;padding:26px 28px;color:#fff;
  background:radial-gradient(120% 140% at 12% 0%,#3A2E6B 0%,#221C3A 45%,#15111F 100%);
  box-shadow:0 10px 28px rgba(38,26,86,.18)}
.md-hero-text{min-width:0}
.md-hero-art{flex:0 0 200px;display:flex;justify-content:flex-end}
.md-hero-art svg{width:200px;height:auto;display:block}
@media (max-width:900px){.md-hero-art{display:none}}
.md-hero h2{margin:8px 0 8px;font-size:27px;font-weight:800;letter-spacing:-.02em;line-height:1.2;color:#fff}
.md-hero p{margin:0;color:#C9C3E2;font-size:13px}
.md-hero .md-badge{display:inline-block;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.18);
  border-radius:999px;padding:3px 10px;font-size:10.5px;letter-spacing:.12em;color:#D6CFFF;font-weight:700}
.md-hero .md-tag{display:inline-flex;gap:6px;align-items:center;margin-top:16px;background:rgba(124,92,252,.22);
  border:1px solid rgba(180,160,255,.35);border-radius:8px;padding:5px 10px;font-size:11px;color:#E4DCFF}
.md-card{background:#fff;border:1px solid #ECE7F7;border-radius:16px;padding:16px 18px 18px;
  box-shadow:0 2px 10px rgba(35,24,77,.04)}
.md-card + .md-card{margin-top:14px}
.md-card-head{display:flex;justify-content:space-between;align-items:center;margin-bottom:4px}
.md-card-title{font-weight:800;font-size:15.5px;color:#1D1B26;display:flex;gap:8px;align-items:center}
.md-chip{font-size:10px;letter-spacing:.14em;color:#9A93B0;border:1px solid #EDE9F6;border-radius:6px;padding:2px 7px}
.md-chip.purple{color:#7C5CFC;background:#F5F1FF;border-color:#E7DFFF;letter-spacing:.06em}
.md-step{display:flex;gap:12px;align-items:flex-start;padding:11px 0;border-bottom:1px solid #F3F0FA}
.md-step:last-child{border-bottom:0;padding-bottom:2px}
.md-num{flex:0 0 30px;height:30px;border-radius:9px;background:#F4F0FF;color:#7C5CFC;font-weight:800;
  font-size:11.5px;display:flex;align-items:center;justify-content:center}
.md-step b{display:block;font-size:13px;color:#241F33;margin-bottom:2px}
.md-step span{font-size:11.5px;color:#8B85A0;line-height:1.45}
.md-api{display:flex;align-items:center;gap:10px;padding:10px 0;border-bottom:1px solid #F3F0FA}
.md-api:last-of-type{border-bottom:0}
.md-api .md-ico{width:26px;height:26px;border-radius:8px;background:#F6F3FF;display:flex;align-items:center;
  justify-content:center;font-size:13px}
.md-api b{font-size:12.5px;color:#241F33;font-weight:600}
.md-api .md-state{margin-left:auto;font-size:11px;font-weight:700;border-radius:999px;padding:3px 9px}
.md-state.on{color:#167A4A;background:#E8F8EF}
.md-state.off{color:#B06A00;background:#FFF4E0}
.md-note{font-size:11.5px;color:#8B85A0;border-top:1px solid #F3F0FA;padding-top:9px;margin-top:2px}
.st-key-market_form_card{border:1px solid #ECE7F7 !important;border-radius:16px !important;background:#fff !important;
  padding:14px 18px 16px !important;box-shadow:0 2px 10px rgba(35,24,77,.04)}
.st-key-market_form_card [data-testid="stFormSubmitButton"] button{border-radius:10px;font-weight:700}
.st-key-market_form_card [data-baseweb="input"] input{border-radius:9px}
.st-key-market_form_card label p{font-size:12.5px !important;font-weight:600 !important;color:#4B4560 !important}
</style>
"""

HERO = """
<div class="md-hero">
  <div class="md-hero-text">
    <span class="md-badge">● ANALYSIS ENGINE</span>
    <h2>데이터를 상품 전략으로.</h2>
    <p>시장 데이터 수집부터 AI 분석, 기획 보고서까지<br>하나의 워크플로우로 완성하세요.</p>
    <div class="md-tag">▣ CLOVA Studio · {model}</div>
  </div>
  <div class="md-hero-art">{chart}</div>
</div>
"""

CHART = """
<svg viewBox="0 0 210 150" fill="none" xmlns="http://www.w3.org/2000/svg">
  <g opacity=".35" stroke="#8E7BE0" stroke-width=".7">
    <path d="M20 118 L105 74 L190 118 L105 162" transform="translate(0,-6)"/>
    <path d="M20 100 L105 56 L190 100 L105 144" transform="translate(0,-6)" opacity=".5"/>
    <path d="M20 82 L105 38 L190 82 L105 126" transform="translate(0,-6)" opacity=".25"/>
  </g>
  <g>
    <rect x="52" y="86" width="20" height="34" rx="3" fill="#6F55D8"/>
    <rect x="78" y="66" width="20" height="54" rx="3" fill="#7C5CFC"/>
    <rect x="104" y="46" width="20" height="74" rx="3" fill="#9B7BFF"/>
    <rect x="130" y="28" width="20" height="92" rx="3" fill="#B79CFF"/>
  </g>
  <path d="M58 78 L88 58 L114 40 L142 20" stroke="#E7DCFF" stroke-width="2" stroke-linecap="round"/>
  <circle cx="142" cy="20" r="3.4" fill="#fff"/>
</svg>
"""

STEPS = [
    ("01", "원본 데이터 수집", "시장 데이터를 내려받아 CSV 로 저장합니다."),
    ("02", "분석 표본 추출", "품목 조건에 맞는 데이터를 고르게 추출합니다."),
    ("03", "AI 상품기획 분석", "CLOVA Studio 가 트렌드와 상품 기획을 분석합니다."),
    ("04", "기획 보고서 저장", "근거가 담긴 Markdown 보고서를 생성합니다."),
]


def _secret(name: str) -> str:
    """secrets.toml 이 없으면 st.secrets 접근이 예외를 낸다 — 빈 값으로 본다."""
    try:
        return str(st.secrets[name]).strip()
    except Exception:
        return ""


def connect_keys() -> tuple[str, str]:
    """환경변수 또는 Streamlit secrets 에서 키를 읽어 환경변수로 옮긴다."""
    data_key = (os.environ.get("DATA_KEY") or _secret("DATA_KEY")).strip()
    ai_key = (os.environ.get("AI_KEY") or _secret("AI_KEY")).strip()
    if data_key:
        os.environ["DATA_KEY"] = data_key
    if ai_key:
        os.environ["AI_KEY"] = ai_key
    return data_key, ai_key


def _kb(size: int) -> str:
    return f"{size / 1024:,.0f}KB" if size < 1024 * 1024 else f"{size / 1024 / 1024:,.1f}MB"


def _init_state() -> None:
    defaults = {K_ITEM: "", K_PURPOSE: DEFAULT_PURPOSE, K_COST: 0,
                K_MARGIN: int(round(DEFAULT_MARGIN * 100)), K_LIMIT: MAX_LIMIT}
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value
    st.session_state.setdefault(K_VER, 0)


def _reset_inputs() -> None:
    for key in (K_ITEM, K_PURPOSE, K_COST, K_MARGIN, K_LIMIT):
        st.session_state.pop(key, None)
    st.session_state[K_VER] = int(st.session_state.get(K_VER, 0)) + 1


def _header() -> None:
    today = datetime.now()
    weekday = "월화수목금토일"[today.weekday()]
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(
        "<div class='md-head'><div>"
        "<p class='md-eyebrow'>MD WORKSPACE</p>"
        "<div class='md-h1'>분석 워크스페이스</div>"
        "<p class='md-sub'>시장 데이터를 분석하고, 근거 있는 상품 기획안을 만들어 보세요.</p>"
        "</div>"
        f"<div class='md-date'>🗓 {today:%Y. %m. %d.} ({weekday})</div></div>",
        unsafe_allow_html=True,
    )


def _workflow_card() -> None:
    rows = "".join(
        f"<div class='md-step'><div class='md-num'>{num}</div>"
        f"<div><b>{title}</b><span>{desc}</span></div></div>"
        for num, title, desc in STEPS
    )
    st.markdown(
        "<div class='md-card'>"
        "<div class='md-card-head'><div class='md-card-title'>분석 워크플로우</div>"
        "<span class='md-chip'>4 STEPS</span></div>"
        f"{rows}</div>",
        unsafe_allow_html=True,
    )


def _status_card(data_key: str, ai_key: str) -> None:
    def row(icon: str, name: str, ok: bool, off_text: str = "설정 필요") -> str:
        state = "연결됨" if ok else off_text
        cls = "on" if ok else "off"
        return (f"<div class='md-api'><div class='md-ico'>{icon}</div><b>{name}</b>"
                f"<span class='md-state {cls}'>{state}</span></div>")

    st.markdown(
        "<div class='md-card'>"
        "<div class='md-card-head'><div class='md-card-title'>API 연결 상태</div>"
        f"<span class='md-chip'>{'정상' if data_key else '확인 필요'}</span></div>"
        + row("▤", "데이터 API", bool(data_key))
        + row("✳", f"CLOVA Studio · {MODEL}", bool(ai_key), off_text="AI 미사용 · 요약 모드")
        + "<div class='md-note'>키는 서버 환경변수로만 넣습니다. "
          "onpod app env set new-product-planning DATA_KEY=… AI_KEY=…</div></div>",
        unsafe_allow_html=True,
    )


def _render_result() -> None:
    result = st.session_state.get("market_result")
    if not result:
        return

    st.success(f"보고서를 만들었습니다 · {result['title']}")
    m1, m2, m3 = st.columns(3)
    m1.metric("조건에 맞는 원본", f"{result['matched']:,}건")
    m2.metric("분석 표본", f"{result['sent']:,}건")
    m3.metric("표본에서 제외", f"{result['skipped']:,}건")
    if result.get("incomplete"):
        st.warning("AI 응답이 길이 제한으로 잘렸습니다. 표본 한도를 줄여 다시 실행하세요.")

    report_path, raw_path = Path(result["report_path"]), Path(result["raw_path"])
    d1, d2 = st.columns(2)
    try:
        d1.download_button(
            "📥 보고서 내려받기 (Markdown)",
            data=report_path.read_bytes(),
            file_name=report_path.name,
            mime="text/markdown",
            width="stretch",
            key="market_dl_report",
        )
        d2.download_button(
            "📥 원본 데이터 내려받기 (CSV)",
            data=raw_path.read_bytes(),
            file_name=raw_path.name,
            mime="text/csv",
            width="stretch",
            key="market_dl_raw",
        )
    except OSError:
        st.caption("파일을 다시 읽지 못했습니다. 아래 지난 보고서 목록을 확인하세요.")

    st.markdown("---")
    st.markdown(result["content"])
    st.caption(
        f"저장 위치: data/outputs/{report_path.name} · 원본 {raw_path.name} "
        f"({_kb(raw_path.stat().st_size) if raw_path.exists() else '파일 없음'})"
    )


def _render_history() -> None:
    with st.expander("🗂 보고서 보관함 · 원본 데이터"):
        if not OUT_DIR.is_dir():
            st.caption("아직 저장된 보고서가 없습니다.")
            return
        files = sorted(
            [p for p in OUT_DIR.iterdir() if p.suffix.lower() in (".md", ".csv")],
            key=lambda p: p.stat().st_mtime, reverse=True,
        )[:12]
        if not files:
            st.caption("아직 저장된 보고서가 없습니다.")
            return
        for path in files:
            try:
                size = _kb(path.stat().st_size)
            except OSError:
                continue
            c1, c2 = st.columns([4, 1])
            c1.caption(f"{path.name} · {size}")
            c2.download_button(
                "내려받기",
                data=path.read_bytes(),
                file_name=path.name,
                mime="text/markdown" if path.suffix.lower() == ".md" else "text/csv",
                key=f"market_hist_{path.name}",
                width="stretch",
            )


def render() -> None:
    data_key, ai_key = connect_keys()
    _init_state()
    _header()

    left, right = st.columns([1.62, 1], gap="large")
    with left:
        badge = f"CLOVA Studio · {MODEL}" if ai_key else "데이터 요약 모드 · AI 미사용"
        st.markdown(HERO.replace("{model}", badge).replace("{chart}", CHART),
                    unsafe_allow_html=True)
        st.write("")
        with st.container(border=True, key="market_form_card"):
            st.markdown(
                "<div class='md-card-head'><div class='md-card-title'>⚙ 분석 설정</div>"
                "<span class='md-chip'>CONFIGURATION</span></div>",
                unsafe_allow_html=True,
            )
            with st.form(f"market_form_{st.session_state[K_VER]}"):
                c1, c2 = st.columns([1, 1.15], gap="medium")
                with c1:
                    item = st.text_input("분석 품목 (선택)", key=K_ITEM,
                                         placeholder="예: 실링팬")
                    st.caption("비워두면 전체 품목을 분석합니다.")
                with c2:
                    purpose = st.text_input("분석 목적 *", key=K_PURPOSE)
                with st.expander("고급 설정 · 원가 · 마진 · 분석 범위"):
                    c3, c4, c5 = st.columns(3, gap="medium")
                    with c3:
                        cost = st.number_input("매입원가 (원, VAT 포함)", min_value=0,
                                               max_value=10**9, step=1000, key=K_COST,
                                               help="0 이면 최소 판매가를 계산하지 않습니다.")
                    with c4:
                        margin_pct = st.number_input("목표 마진율 (%)", min_value=0,
                                                     max_value=99, step=1, key=K_MARGIN)
                    with c5:
                        limit = st.number_input("표본 한도 (글자 수)", min_value=MIN_LIMIT,
                                                max_value=MAX_LIMIT, step=1000, key=K_LIMIT,
                                                help="작을수록 빠르고 저렴합니다.")
                b1, b2 = st.columns([1, 1])
                run = b1.form_submit_button("▶ 분석 실행", type="primary", width="stretch")
                reset = b2.form_submit_button("↻ 초기화", width="stretch")

        if reset:
            _reset_inputs()
            st.rerun()

        if run:
            if cost and not item.strip():
                st.error("매입원가를 적용하려면 분석 품목을 입력하세요.")
            elif not data_key:
                st.error("데이터 API 키가 없어 실행하지 않았습니다. 오른쪽 연결 상태를 확인하세요.")
            else:
                st.session_state.pop("market_result", None)
                try:
                    with st.spinner("시장 데이터를 내려받고 보고서를 만드는 중..."):
                        result = run_analysis(
                            item.strip(), purpose.strip(), int(cost), margin_pct / 100,
                            output_dir=str(OUT_DIR), limit=int(limit),
                        )
                except ValueError as exc:
                    st.error(str(exc))
                except Exception as exc:  # 네트워크·저장 오류
                    st.error(f"분석을 끝내지 못했습니다: {exc}")
                else:
                    st.session_state["market_result"] = result

    with right:
        _workflow_card()
        _status_card(data_key, ai_key)
        if not data_key:
            st.caption("데이터 키를 넣은 뒤 이 화면을 새로 고치면 상태가 「연결됨」으로 바뀝니다.")
        elif not ai_key:
            st.caption("AI 키가 없어 규칙 기반 요약 보고서를 만듭니다. AI 기획안은 CLOVA Studio 키를 넣으면 켜집니다.")

    st.write("")
    _render_result()
    _render_history()
