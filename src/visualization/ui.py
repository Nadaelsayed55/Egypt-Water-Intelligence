"""Shared UI: theme (dark blue + gold + glass cards from the design references), i18n, chart helpers."""
from __future__ import annotations
import base64
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st
from src.config import ASSETS, NAVY, BLUE, LIGHT_BLUE, GOLD

PALETTE = [BLUE, GOLD, LIGHT_BLUE, "#2E8B57", "#C0562F", "#6B4C9A", "#5F7A8A"]

T = {  # minimal bilingual labels (navigation + headings). Analytical text and warnings stay in English.
    "Overview": "نظرة عامة", "Water Analysis": "تحليل المياه", "Agriculture": "الزراعة", "Electricity": "الكهرباء",
    "Climate & Economy": "المناخ والاقتصاد", "Machine Learning": "التعلم الآلي", "Scenario Analysis": "تحليل السيناريوهات",
    "AI Chatbot": "المساعد الذكي", "Egypt Water Impact & Intelligence": "مصر: أثر المياه والذكاء التحليلي",
    "Advanced Analysis": "التحليل المتقدم", "Crop clusters & water efficiency": "تجميع المحاصيل وكفاءة المياه",
    "2030 water gap": "فجوة المياه 2030", "Year anomalies": "السنين الشاذة",
}


def tr(key: str) -> str:
    return T.get(key, key) if st.session_state.get("lang") == "العربية" else key


def _b64(path) -> str:
    return base64.b64encode(open(path, "rb").read()).decode()


def inject_css():
    rtl = "direction: rtl;" if st.session_state.get("lang") == "العربية" else ""
    st.markdown(f"""
<style>
.stApp {{ background: linear-gradient(160deg,#EAF3FB 0%,#F7FAFD 55%,#EEF4FA 100%); }}
[data-testid="stMainBlockContainer"] {{ {rtl} }}
[data-testid="stSidebar"] {{ background: linear-gradient(180deg,{NAVY} 0%,#123B66 100%); }}
[data-testid="stSidebar"] * {{ color: #F2F6FA !important; }}
[data-testid="stSidebar"] a[aria-current="page"], [data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] {{
   background: linear-gradient(90deg,{GOLD},#E8C766); border-radius: 10px; }}
[data-testid="stSidebar"] a[aria-current="page"] * {{ color: {NAVY} !important; font-weight: 700; }}
h1,h2,h3 {{ color: {NAVY}; }}
.glass {{ background: rgba(255,255,255,.62); backdrop-filter: blur(10px); border: 1px solid rgba(255,255,255,.9);
   border-radius: 18px; padding: 16px 20px; box-shadow: 0 6px 24px rgba(11,42,74,.10); margin-bottom: 12px; }}
.kpi {{ text-align:center; }} .kpi .v {{ font-size: 1.9rem; font-weight: 800; color: {NAVY}; }}
.kpi .l {{ font-size:.85rem; color:#4a6178; }} .kpi .s {{ font-size:.72rem; color:#7a8da0; }}
.kpi {{ border-top: 4px solid {GOLD}; }}
.banner {{ border-radius: 18px; padding: 22px 28px; color: white; margin-bottom: 14px;
   background-image: linear-gradient(90deg, rgba(11,42,74,.92), rgba(11,42,74,.55)), url('data:image/jpeg;base64,{_b64(ASSETS/'banner.jpg')}');
   background-size: cover; background-position: center; }}
.banner h1 {{ color: white; margin:0; font-size: 2rem; }} .banner h1 span {{ color: {GOLD}; }}
.banner p {{ margin: 4px 0 0 0; color:#dbe7f3; }}
.warn {{ background: rgba(212,166,58,.15); border-left: 5px solid {GOLD}; border-radius: 10px; padding: 10px 14px; margin: 8px 0; color:#4b3a07; }}
.tag {{ display:inline-block; padding:2px 10px; border-radius: 999px; font-size:.75rem; font-weight:700; margin-right:6px; }}
.tag-actual {{ background:#DCEBFA; color:{NAVY}; }} .tag-pred {{ background:#FBEFCF; color:#6b4c00; }} .tag-scn {{ background:#F3DDD6; color:#7a2a12; }}
</style>""", unsafe_allow_html=True)


def banner(title: str, subtitle: str):
    st.markdown(f'<div class="banner"><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)


def kpi(col, label, value, sub=""):
    col.markdown(f'<div class="glass kpi"><div class="v">{value}</div><div class="l">{label}</div><div class="s">{sub}</div></div>',
                 unsafe_allow_html=True)


def warn(text: str):
    st.markdown(f'<div class="warn">⚠️ {text}</div>', unsafe_allow_html=True)


def tag(kind: str) -> str:
    return {"actual": '<span class="tag tag-actual">HISTORICAL ACTUAL</span>',
            "pred": '<span class="tag tag-pred">MODEL PREDICTION</span>',
            "scn": '<span class="tag tag-scn">HYPOTHETICAL SCENARIO</span>'}[kind]


def style_fig(fig: go.Figure, title: str | None = None, height: int = 380) -> go.Figure:
    fig.update_layout(title=title, height=height, template="plotly_white", colorway=PALETTE,
                      paper_bgcolor="rgba(255,255,255,0.55)", plot_bgcolor="rgba(255,255,255,0.0)",
                      font=dict(color=NAVY), margin=dict(l=20, r=20, t=50 if title else 20, b=20),
                      legend=dict(orientation="h", y=-0.2))
    return fig


def setup_page(title_key: str, subtitle: str):
    inject_css()
    banner(tr(title_key), subtitle)


def sidebar_controls():
    with st.sidebar:
        st.markdown(f"### 💧 Egypt Water Intelligence")
        st.radio("Language / اللغة", ["English", "العربية"], key="lang", horizontal=True)
        st.caption("Data: 2000-2023 · FAO, FAOSTAT, Ember, EIA, ERA5, World Bank")
