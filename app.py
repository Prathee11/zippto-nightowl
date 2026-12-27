"""Zippto Night Owl: premium analytics dashboard.  Run: streamlit run app.py"""
import base64, json, pathlib, time
import numpy as np, pandas as pd, plotly.express as px, plotly.graph_objects as go
import streamlit as st, streamlit.components.v1 as components
embed = (lambda html, height: st.iframe(html, height=height)) if hasattr(st, 'iframe') else (lambda html, height: components.html(html, height=height))

st.set_page_config(page_title="Zippto Night Owl", page_icon="🌙", layout="wide")
ROOT = pathlib.Path(__file__).parent; ASSETS = ROOT / "assets"
CITIES = {"Bengaluru": (12.97, 77.59), "Mumbai": (19.07, 72.88), "Gurugram": (28.46, 77.03), "Hyderabad": (17.38, 78.48)}
THEMES = {
    "dark": dict(bg="#0B1020", surface="#151C36", surface2="#1B2444", line="#2B3A67", ink="#F1F5FF", muted="#C1CAE1", tpl="plotly_dark", grid="#1f2a4d"),
    "light": dict(bg="#F7F4FC", surface="#FFFFFF", surface2="#EFE9FB", line="#D9CFEF", ink="#211735", muted="#514963", tpl="plotly_white", grid="#E6EAF4")}
ACC = dict(night="#7C5CFF", day="#FFB020", good="#16A34A", bad="#E5484D", blue="#3B82F6")

# ---------- helpers ----------
ICONS = {
    'moon': (
        '<svg class="lucide lucide-moon" xmlns="http://www.w3.org/2000/svg" width="24" '
        'height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" > <path d="M20.985 12.486a9 9 0 1 '
        '1-9.473-9.472c.405-.022.617.46.402.803a6 6 0 0 0 8.268 8.268c.344-.215.825-.004.803.401"'
        ' /> </svg>'
    ),
    'package': (
        '<svg class="lucide lucide-package" xmlns="http://www.w3.org/2000/svg" width="24" '
        'height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" > <path d="M11 21.73a2 2 0 0 0 2 0l7-4A2 '
        '2 0 0 0 21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 '
        '1.73z" /> <path d="M12 22V12" /> <polyline points="3.29 7 12 12 20.71 7" /> <path '
        'd="m7.5 4.27 9 5.15" /> </svg>'
    ),
    'wallet': (
        '<svg class="lucide lucide-wallet" xmlns="http://www.w3.org/2000/svg" width="24" '
        'height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" > <path d="M19 7V4a1 1 0 0 0-1-1H5a2 2 0 '
        '0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1" /> <path '
        'd="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4" /> </svg>'
    ),
    'shopping-cart': (
        '<svg class="lucide lucide-shopping-cart" xmlns="http://www.w3.org/2000/svg" width="24" '
        'height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" > <path d="m2.05 2.05 1.099-.028a1 1 0 0 '
        '1 1.008.815l2.69 14.347A1 1 0 0 0 7.83 18H18" /> <path d="M4.563 5h16.435a1 1 0 0 1 .981'
        ' 1.204l-1.026 6.226A2 2 0 0 1 18.962 14H6.25" /> <circle cx="18" cy="20" r="2" /> '
        '<circle cx="8" cy="20" r="2" /> </svg>'
    ),
    'trending-up': (
        '<svg class="lucide lucide-trending-up" xmlns="http://www.w3.org/2000/svg" width="24" '
        'height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" > <path d="M16 7h6v6" /> <path d="m22 '
        '7-8.5 8.5-5-5L2 17" /> </svg>'
    ),
    'repeat': (
        '<svg class="lucide lucide-repeat" xmlns="http://www.w3.org/2000/svg" width="24" '
        'height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" > <path d="m17 2 4 4-4 4" /> <path d="M3 '
        '11v-1a4 4 0 0 1 4-4h14" /> <path d="m7 22-4-4 4-4" /> <path d="M21 13v1a4 4 0 0 1-4 4H3"'
        ' /> </svg>'
    ),
    'clock': (
        '<svg class="lucide lucide-clock" xmlns="http://www.w3.org/2000/svg" width="24" '
        'height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" > <circle cx="12" cy="12" r="10" /> <path'
        ' d="M12 6v6l4 2" /> </svg>'
    ),
    'chart-line': (
        '<svg class="lucide lucide-chart-line" xmlns="http://www.w3.org/2000/svg" width="24" '
        'height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" > <path d="M3 3v16a2 2 0 0 0 2 2h16" /> '
        '<path d="m19 9-5 5-4-4-3 3" /> </svg>'
    ),
    'truck': (
        '<svg class="lucide lucide-truck" xmlns="http://www.w3.org/2000/svg" width="24" '
        'height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" > <path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0'
        ' 0 0-2 2v11a1 1 0 0 0 1 1h2" /> <path d="M15 18H9" /> <path d="M19 18h2a1 1 0 0 0 '
        '1-1v-3.65a1 1 0 0 0-.22-.624l-3.48-4.35A1 1 0 0 0 17.52 8H14" /> <circle cx="17" cy="18"'
        ' r="2" /> <circle cx="7" cy="18" r="2" /> </svg>'
    ),
    'flask-conical': (
        '<svg class="lucide lucide-flask-conical" xmlns="http://www.w3.org/2000/svg" width="24" '
        'height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" > <path d="M14 2v6a2 2 0 0 0 .245.96l5.51'
        ' 10.08A2 2 0 0 1 18 22H6a2 2 0 0 1-1.755-2.96l5.51-10.08A2 2 0 0 0 10 8V2" /> <path '
        'd="M6.453 15h11.094" /> <path d="M8.5 2h7" /> </svg>'
    ),
    'map-pin': (
        '<svg class="lucide lucide-map-pin" xmlns="http://www.w3.org/2000/svg" width="24" '
        'height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" > <path d="M20 10c0 4.993-5.539 '
        '10.193-7.399 11.799a1 1 0 0 1-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0" /> '
        '<circle cx="12" cy="10" r="3" /> </svg>'
    ),
    'chart-column': (
        '<svg class="lucide lucide-chart-column" xmlns="http://www.w3.org/2000/svg" width="24" '
        'height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" > <path d="M3 3v16a2 2 0 0 0 2 2h16" /> '
        '<path d="M18 17V9" /> <path d="M13 17V5" /> <path d="M8 17v-3" /> </svg>'
    ),
    'table': (
        '<svg class="lucide lucide-table" xmlns="http://www.w3.org/2000/svg" width="24" '
        'height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" > <path d="M12 3v18" /> <rect width="18" '
        'height="18" x="3" y="3" rx="2" /> <path d="M3 9h18" /> <path d="M3 15h18" /> </svg>'
    ),
}

@st.cache_data
def icon(name: str, color: str = "currentColor", size: int = 20) -> str:
    p = ASSETS / "icons" / f"{name}.svg"
    s = (p.read_text() if p.exists() else ICONS.get(name, "")).replace("currentColor", color)
    if not s: return ""
    return s.replace('width="24"', f'width="{size}"').replace('height="24"', f'height="{size}"')

@st.cache_data
def img64(name: str) -> str:
    for ext in ("jpg", "jpeg", "png"):          # drop your own hero.jpg here to override
        p = next((q for q in (ASSETS / "images" / f"{name}.{ext}", ROOT / f"{name}.{ext}", ASSETS / f"{name}.{ext}") if q.exists()), None)
        if p: return f"data:image/{'jpeg' if ext != 'png' else 'png'};base64," + base64.b64encode(p.read_bytes()).decode()
    return ""

@st.cache_data(show_spinner=False)
def load() -> pd.DataFrame:
    d = pd.read_csv(ROOT / "dashboard_data.csv.gz", parse_dates=["order_date"])
    d["time"] = np.where(d.night == 1, "Night", "Day"); d["grp"] = d.grp.fillna("unassigned")
    for c in ["gmv", "cm", "var_cm", "net_rev", "refund"]: d[c] = pd.to_numeric(d[c], errors="coerce").fillna(0)
    d["week"] = d.order_date.dt.to_period("W-SUN").dt.start_time
    return d

def kpis(x: pd.DataFrame) -> dict:
    if x.empty: return {}
    per = x.groupby("customer_id").size()
    return dict(orders=len(x), gmv=x.gmv.sum(), aov=x.gmv.mean(), cm=x.cm.mean(), repeat=100 * (per >= 2).mean(), ontime=100 * x.on_time.mean())

@st.cache_data
def to_csv(x: pd.DataFrame) -> bytes: return x.to_csv(index=False).encode()

# ---------- state, theme ----------
st.session_state.setdefault("page", "Overview")
dark = st.sidebar.toggle("Dark mode", True, key="dark"); T = THEMES["dark" if dark else "light"]
CSS = """<style>
:root { --focus:__FOCUS__; --bg:__BG__; --surface:__SURF__; --surface2:__SURF2__; --line:__LINE__; --ink:__INK__; --muted:__MUTED__; --p1:#5420A8; --p2:#873BEB; --yel:#FFD600; }
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] { background: var(--bg); color: var(--ink); font-family: Inter, 'Segoe UI', sans-serif; }
header[data-testid="stHeader"] { background: var(--bg); } header[data-testid="stHeader"] * { color: var(--ink) !important; }
.block-container { padding: 1.2rem 2rem 3rem; max-width: 1450px; }
section[data-testid="stSidebar"] { background: var(--surface); border-right: 1px solid var(--line); }
.stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp p,.stApp label,.stApp li,.stApp span,.stApp small,[data-testid="stCaptionContainer"],[data-testid="stWidgetLabel"] * { color: var(--ink); }
[data-testid="stCaptionContainer"] * { color: var(--muted); }
/* buttons */
.stApp [data-testid="stBaseButton-secondary"] { background: var(--surface); border: 1px solid var(--line); border-radius: 12px; transition: transform .15s, box-shadow .15s, border-color .15s; }
.stApp [data-testid="stBaseButton-secondary"] * { color: var(--ink) !important; }
.stApp [data-testid="stBaseButton-primary"] { background: linear-gradient(135deg,var(--p1),var(--p2)); border: 0; border-radius: 12px; box-shadow: 0 6px 16px rgba(84,32,168,.35), inset 4px 0 0 var(--yel); }
.stApp [data-testid="stBaseButton-primary"] * { color: #fff !important; }
.stApp [data-testid^="stBaseButton"]:hover { transform: translateY(-1px); border-color: var(--p2); box-shadow: 0 6px 14px rgba(0,0,0,.2); }
/* inputs, dropdowns, popovers */
.stApp div[data-baseweb="select"] > div, .stApp div[data-baseweb="input"], .stApp div[data-baseweb="base-input"], .stApp input, .stApp textarea { background: var(--surface) !important; color: var(--ink) !important; border-color: var(--line) !important; }
.stApp div[data-baseweb="select"] * { color: var(--ink); } .stApp div[data-baseweb="select"] svg { fill: var(--ink); }
div[data-baseweb="popover"] > div, div[data-baseweb="popover"] ul, div[data-baseweb="calendar"], div[data-baseweb="calendar"] * { background: var(--surface) !important; color: var(--ink) !important; }
li[role="option"]:hover, li[aria-selected="true"] { background: var(--surface2) !important; }
span[data-baseweb="tag"] { background: var(--p2) !important; } span[data-baseweb="tag"] * { color: #fff !important; }
[data-testid="stSlider"] *, [data-testid="stCheckbox"] *, [data-testid="stToggle"] *, [data-testid="stRadio"] * { color: var(--ink); }
[data-testid="stSidebar"] input::placeholder {
    color:var(--muted) !important; -webkit-text-fill-color:var(--muted) !important; opacity:1 !important;
}
[data-testid="stSidebar"] [data-testid="stMultiSelect"] [role="group"],
[data-testid="stSidebar"] [data-testid="stMultiSelect"] button[aria-haspopup="listbox"] {
    background:var(--surface) !important; color:var(--ink) !important; border-color:var(--line) !important;
}
/* metrics, expanders, tabs */
[data-testid="stMetric"] { background: var(--surface); border: 1px solid var(--line); border-radius: 14px; padding: 12px 14px; box-shadow: 0 4px 12px rgba(0,0,0,.08); }
[data-testid="stMetric"] * { color: var(--ink) !important; } [data-testid="stMetricLabel"] * { color: var(--muted) !important; }
[data-testid="stExpander"] { background: var(--surface); border: 1px solid var(--line); border-radius: 12px; } [data-testid="stExpander"] * { color: var(--ink); }
[data-testid="stDownloadButton"] button { background: linear-gradient(135deg,var(--p1),var(--p2)); border: 0; border-radius: 12px; } [data-testid="stDownloadButton"] button * { color: #fff !important; }
/* Only the actual orders per store-night comparison badge. */
.st-key-break_even_actual [data-testid="stMetricDelta"] {
    --badge-bg:var(--surface2); --badge-ink:var(--ink);
    background:var(--badge-bg) !important;
}
.st-key-break_even_actual [data-testid="stMetricDelta"]:has([data-testid="stMetricDeltaIcon-Down"]) {
    --badge-bg:__LOSS_BG__; --badge-ink:__LOSS_TEXT__;
}
.st-key-break_even_actual [data-testid="stMetricDelta"]:has([data-testid="stMetricDeltaIcon-Up"]) {
    --badge-bg:__GAIN_BG__; --badge-ink:__GAIN_TEXT__;
}
.st-key-break_even_actual [data-testid="stMetricDelta"],
.st-key-break_even_actual [data-testid="stMetricDelta"] * {
    color:var(--badge-ink) !important;
}
.st-key-break_even_actual [data-testid="stMetricDelta"] svg { fill:currentColor !important; }
/* tables */
.tblw { overflow: auto; border: 1px solid var(--line); border-radius: 12px; background: var(--surface); }
.tbl { width: 100%; border-collapse: collapse; font-size: .85rem; }
.tbl th { position: sticky; top: 0; background: var(--surface2); color: var(--muted); text-align: left; padding: 8px 12px; font-weight: 600; }
.tbl td { padding: 7px 12px; border-top: 1px solid var(--line); color: var(--ink); } .tbl tr:hover td { background: rgba(135,59,235,.10); }
/* motion + components */
@keyframes fadeUp { from { opacity:0; transform: translateY(14px); } to { opacity:1; transform:none; } }
div[data-testid="stVerticalBlock"] > div { animation: fadeUp .55s ease both; }
.herob { text-align:center; margin-bottom:16px; }
.herob img { width:auto; max-width:100%; max-height:430px; border-radius:20px; box-shadow:0 14px 36px rgba(40,20,90,.45); }
.hero { position:relative; border-radius:20px; overflow:hidden; min-height:210px; margin-bottom:16px; background-size:cover; background-position:center; display:flex; align-items:center; }
.stApp .hero .txt { padding:28px 36px; max-width:640px; } .stApp .hero h1 { color:#fff; margin:0 0 6px; font-size:2.1rem; } .stApp .hero p { color:#dcd8ff; margin:2px 0; }
.stApp .sec { display:flex; align-items:center; gap:10px; margin:22px 0 8px; font-weight:700; font-size:1.15rem; color:var(--ink); }
.stApp .insight, .stApp .insight * { color:var(--ink); }
.insight { background:var(--surface); border:1px solid var(--line); border-left:4px solid var(--p2); border-radius:12px; padding:12px 16px; margin-bottom:10px; transition:transform .2s, box-shadow .2s; }
.insight:hover { transform:translateY(-2px); box-shadow:0 8px 20px rgba(0,0,0,.18); }
@media (prefers-reduced-motion: reduce) { * { animation:none !important; transition:none !important; } }

/* Match the dashboard switch even if the browser's Streamlit theme differs. */
.stApp [data-testid="stCaptionContainer"] { opacity:1 !important; }
.stApp [data-testid="stCaptionContainer"] p {
    color:var(--muted) !important; font-size:.92rem; line-height:1.5;
}
.stApp [data-testid="stBottom"], .stApp [data-testid="stBottom"] > div,
.stApp [data-testid="stBottomBlockContainer"] { background:var(--bg) !important; }
.stApp [data-testid="stChatInput"] > div {
    background:var(--surface) !important; border:1px solid var(--muted) !important;
    border-radius:18px; box-shadow:0 4px 16px rgba(0,0,0,.09);
}
.stApp [data-testid="stChatInput"]:focus-within > div {
    outline:2px solid var(--focus); outline-offset:2px;
}
.stApp [data-testid="stChatInput"] > div div {
    background:transparent !important; color:var(--muted) !important;
}
.stApp [data-testid="stChatInput"] textarea {
    background:transparent !important; color:var(--ink) !important;
    -webkit-text-fill-color:var(--ink) !important; caret-color:var(--focus); font-size:1rem;
}
.stApp [data-testid="stChatInput"] textarea::placeholder {
    color:var(--muted) !important; -webkit-text-fill-color:var(--muted) !important; opacity:1 !important;
}
.stApp [data-testid="stChatInputSubmitButton"] {
    background:#6525C3 !important; color:white !important; opacity:1 !important;
}
.stApp [data-testid="stChatInputSubmitButton"]:disabled {
    background:var(--surface2) !important; color:var(--muted) !important;
}
.stApp [data-testid="stChatInputSubmitButton"] svg { fill:currentColor !important; color:inherit !important; }
.stApp [data-testid="stChatMessage"] {
    background:var(--surface) !important; color:var(--ink) !important;
    border:1px solid var(--line); border-radius:16px; padding:1rem;
}
.stApp [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    background:var(--surface2) !important;
}
.stApp [data-testid="stChatMessage"] [data-testid="stText"] span {
    font:500 1rem/1.55 Inter,'Segoe UI',sans-serif; color:var(--ink) !important; overflow-wrap:anywhere;
}
.stApp [data-testid^="stChatMessageAvatar"] { background:#5726AB !important; }
.stApp [data-testid^="stChatMessageAvatar"] span { color:white !important; }
.stApp [data-testid="stExpander"] details,
.stApp [data-testid="stExpander"] summary {
    background:var(--surface) !important; border-color:var(--line) !important;
    border-radius:12px; color:var(--ink) !important;
}
.stApp [data-testid="stExpander"] summary *,
.stApp [data-testid="stSelectbox"] [data-baseweb="select"] * { color:var(--ink) !important; }
.stApp [data-testid="stExpander"] summary:hover,
.stApp [data-testid="stExpander"] details[open] > summary { background:var(--surface2) !important; }
.stApp [data-testid="stCode"], .stApp [data-testid="stCode"] pre,
.stApp [data-testid="stCode"] code, .stApp [data-testid="stCode"] button {
    color:var(--ink) !important; background:var(--surface2) !important;
}
.stApp [data-testid="stCode"] pre { padding-right:3rem; }
.stApp [data-testid="stCode"] pre code, .stApp [data-testid="stCode"] pre span {
    color:var(--ink) !important; font-size:.93rem; line-height:1.6; overflow-wrap:anywhere;
}
.stApp [data-testid="stCode"] pre span.token:is(.keyword,.function,.number) {
    color:var(--focus) !important; font-weight:600;
}
.stApp [data-testid="stSelectbox"] [role="group"],
.stApp [data-testid="stSelectbox"] button[aria-haspopup="listbox"],
[role="listbox"][data-rac], [role="listbox"][data-rac] [role="option"],
div[data-baseweb="popover"] [role="listbox"], div[data-baseweb="popover"] [role="option"] {
    color:var(--ink) !important; background:var(--surface) !important;
}
.stApp [data-testid="stSelectbox"] [role="group"]:focus-within { border-color:var(--focus) !important; }
[role="listbox"][data-rac] [role="option"] *,
div[data-baseweb="popover"] [role="option"] * { color:var(--ink) !important; }
div[data-baseweb="popover"] [role="option"]:is(:hover,[aria-selected="true"]),
[role="listbox"][data-rac] [role="option"]:is(:hover,[data-focused],[data-selected]) {
    background:var(--surface2) !important; box-shadow:inset 3px 0 var(--focus);
}
.stApp [data-testid="stChatMessage"] .tblw table.tbl { margin:0; font-size:.95rem; font-variant-numeric:tabular-nums; }
.stApp [data-testid="stChatMessage"] .tblw table.tbl :is(td,th) {
    border-color:var(--line); color:var(--ink); padding:.55rem .8rem; text-align:left;
}
.stApp [data-testid="stChatMessage"] .tblw table.tbl th { background:var(--surface2); }
.stApp [data-testid="stChatMessage"] .tblw table.tbl td { white-space:nowrap; }
.stApp [data-testid="stChatMessage"] .tblw { margin-bottom:1rem; }
.stApp [data-testid="stChatMessage"] .tblw:focus-visible { outline:2px solid var(--focus); }
</style>"""
for k_, v_ in {"__FOCUS__": "#BBA5FF" if dark else "#5D23AD", "__BG__": T["bg"], "__SURF__": T["surface"], "__SURF2__": T["surface2"], "__LINE__": T["line"], "__INK__": T["ink"], "__MUTED__": T["muted"]}.items(): CSS = CSS.replace(k_, v_)
# Match the badge to the app switch, independently of Streamlit's native theme.
loss_bg, loss_text = ("#512337", "#FFD0D9") if dark else ("#FFE8ED", "#911431")
gain_bg, gain_text = ("#103F36", "#A4F6D7") if dark else ("#DDF8EC", "#095939")
CSS = CSS.replace("__LOSS_BG__", loss_bg).replace("__LOSS_TEXT__", loss_text)
CSS = CSS.replace("__GAIN_BG__", gain_bg).replace("__GAIN_TEXT__", gain_text)
st.markdown(CSS, unsafe_allow_html=True)

def table(df, height=380, index=False, *, chat_result=False):
    """Theme-aware HTML table (follows light/dark mode, unlike the native grid)."""
    if chat_result:
        df = df.rename(columns=lambda name: " ".join({"grp":"Group", "gmv":"GMV", "pct":"%", "id":"ID", "utc":"UTC"}.get(w, w.capitalize() if i == 0 else w) for i, w in enumerate(str(name).split("_"))))
    html = df.to_html(index=index, border=0, classes="tbl", escape=True,
                      float_format=None if chat_result else lambda v: f"{v:,.2f}", na_rep="—" if chat_result else "")
    st.markdown(f'<div class="tblw" tabindex="0" style="max-height:{height}px">{html}</div>', unsafe_allow_html=True)

BANDC = {"1 Night 00-04": "#7C5CFF", "2 Morning 04-12": "#FFD600", "3 Afternoon 12-17": "#3B82F6", "4 Evening 17-22": "#F472B6", "5 Late 22-24": "#14B8A6"}

def style(fig, h=380):
    fig.update_layout(template=T["tpl"], height=h, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", transition=dict(duration=450),
                      font=dict(family="Inter, Segoe UI, sans-serif", color=T["ink"]), margin=dict(l=10, r=10, t=55, b=10), legend_title_text="")
    fig.update_xaxes(gridcolor=T["grid"]); fig.update_yaxes(gridcolor=T["grid"]); return fig

def section(title, ic): st.markdown(f'<div class="sec">{icon(ic, ACC["night"], 22)}{title}</div>', unsafe_allow_html=True)
COL = {"Night": ACC["night"], "Day": ACC["day"]}

# ---------- first-load experience ----------
raw = load()
if "loaded" not in st.session_state:
    bar = st.progress(0, text="Loading orders…")
    for i, msg in enumerate(["Reading data", "Applying IST fixes", "Building metrics", "Ready"]): time.sleep(.12); bar.progress((i + 1) * 25, text=msg)
    bar.empty(); st.session_state.loaded = True; st.toast("Dashboard ready", icon="✅")

# ---------- sidebar: navigation + filters ----------
st.sidebar.markdown(f'<div class="sec" style="margin-top:0">{icon("moon", ACC["night"], 24)} Zippto Night Owl</div>', unsafe_allow_html=True)
NAV = [("Overview", ":material/dashboard:"), ("Unit economics", ":material/payments:"), ("Experiment", ":material/science:"),
       ("Cities & stores", ":material/storefront:"), ("Ask the data", ":material/chat:"), ("Data explorer", ":material/table_view:")]
for name, ic in NAV:
    if st.sidebar.button(name, icon=ic, use_container_width=True, type="primary" if st.session_state.page == name else "secondary", key=f"nav_{name}"):
        st.session_state.page = name; st.rerun()
st.sidebar.markdown("---")
def render_chat():
    """Session-local question history. Verified answers run without a model key."""
    import re
    import os

    st.title("Ask the data")
    st.caption("Full study · 16 weeks of delivered orders · IST · launch on 28 September 2026. Order filters do not apply here.")
    try:
        import chat
    except ImportError as exc:
        st.error(f"Missing chat dependency: {exc.name}. Check chat.py and requirements.txt, then redeploy.")
        return
    files = ["exp_users.csv", "quality.csv", "store_nights.csv"]
    missing = [name for name in files if not (ROOT / name).is_file()]
    if missing:
        st.error("Add these files alongside app.py on the deployed branch: " + ", ".join(missing))
        return
    try:
        key = st.secrets.get("GEMINI_API_KEY", "")
        model = st.secrets.get("GEMINI_MODEL", "")
    except Exception:
        key, model = "", ""
    key = key or os.getenv("GEMINI_API_KEY", "")
    model = model or os.getenv("GEMINI_MODEL", "")
    history = st.session_state.setdefault("zippto_messages", [])
    ai = False
    if key:
        ai = st.toggle("Use Gemini for questions outside the catalog", value=False, key="zippto_ai")
        if ai:
            st.caption("Custom prompts and the table schema are sent to Gemini. Avoid entering personal information. Check generated SQL before relying on results.")
    else:
        st.caption("Guided chat is active. Ask one of 17 supported questions in your own words, or type Q1–Q17. Free-form AI is optional.")

    def match_prompt(prompt):
        text = re.sub(r"[^a-z0-9]+", " ", prompt.lower()).strip()
        match = re.fullmatch(r"(?:q|question)?\s*(\d{1,2})", text)
        if match:
            return chat.QUESTIONS.get(int(match.group(1)))
        # Avoid silently substituting all-city results for a city-specific request.
        if any(city.lower() in text for city in CITIES) or re.search(r"\b(?:today|yesterday|last week|last month|forecast|tomorrow|predict)\b", text):
            return None
        rules = [
            (14, r"\bbreak ?even\b"),
            (10, r"\b(?:duplicates?|deduplication|deduplicate)\b"),
            (11, r"\b(?:utc|timezone|time zone)\b"),
            (8, r"\b(?:repeat|repeated|repeaters|retention)\b"),
            (5, r"\b(?:on time|punctual|promised minutes|late deliveries)\b"),
            (9, r"\brefund(?:s|ed)?\b.*\b(?:rate|percentage|percent|share)\b|\b(?:rate|percentage|percent|share)\b.*\brefund(?:s|ed)?\b"),
            (13, r"\b(?:novelty|weekly lift|lift by week|week by week|lift over time)\b"),
            (16, r"\b(?:busiest|peak) (?:night )?hour\b|\borders (?:per|by) hour\b"),
            (15, r"\bstores?\b.*\b(?:worst|best|profit|margin|contribution|loses|loss)\b|\b(?:worst|best|profit|margin|contribution|loses|loss)\b.*\bstores?\b"),
            (7, r"\bcit(?:y|ies)\b.*\b(?:loses|lost|loss|worst|negative|lowest|least)\b|\b(?:worst|lowest|negative|least|loses|loss)\b.*\bcit(?:y|ies)\b"),
            (2, r"\b(?:gmv|sales)\b.*\bcit(?:y|ies)\b|\bcit(?:y|ies)\b.*\b(?:gmv|sales)\b"),
            (17, r"\b(?:margin|contribution|profit)\b.*\bcit(?:y|ies)\b|\bcit(?:y|ies)\b.*\b(?:margin|contribution|profit)\b"),
            (12, r"\b(?:lift|night orders per assigned user|orders per user|frequency lift)\b"),
            (4, r"\b(?:aov|average order value|average basket)\b"),
            (3, r"\b(?:share|percentage|percent|proportion)\b.*\bnight\b|\bnight\b.*\b(?:share|percentage|percent|proportion)\b"),
            (6, r"\b(?:margin|profitability|profitable|make money|lose money|loss per order|profit per order)\b"),
            (1, r"\b(?:delivered orders|orders after cleaning|cleaned orders|total orders)\b"),
        ]
        for number, pattern in rules:
            if re.search(pattern, text):
                return chat.QUESTIONS.get(number)
        return None

    def run_query(sql):
        users = pd.read_csv(ROOT / "exp_users.csv")
        quality = pd.read_csv(ROOT / "quality.csv")
        nights = pd.read_csv(ROOT / "store_nights.csv", parse_dates=["order_date"])
        conn = chat.connect(raw, users, quality, nights)
        try:
            return chat.run(conn, sql)
        finally:
            conn.close()

    def answer(prompt, picked=None):
        item = {"prompt":prompt}
        spec = picked or match_prompt(prompt)
        try:
            if spec:
                sql = spec["sql"]
                result = run_query(sql)
                item.update(label=spec["label"], text=spec["say"](result), result=result, sql=sql)
            elif ai:
                count = st.session_state.get("zippto_ai_count",0)
                if count >= 15:
                    return dict(prompt=prompt, text="This session has reached 15 AI requests. The verified questions remain available.")
                st.session_state.zippto_ai_count = count+1
                custom = chat.gemini_sql(prompt,key,models=(model,)) if model else chat.gemini_sql(prompt,key)
                sql = chat.validate_sql(custom)
                result = run_query(sql)
                item.update(label="Generated SQL",text=f"Returned {len(result)} rows (maximum 200). Review the query below.", result=result,sql=sql)
            else:
                suggestion=chat.closest(prompt)
                item["text"]="I couldn't confidently match that to a supported question. Choose one from the list above."
                if suggestion:
                    item["text"]+=" A related option is " + suggestion["label"] + "."
        except Exception as exc:
            item["text"]=("The custom request could not be completed. Try a verified question." if not spec else
                          "The verified query could not run. Check chat.py, the dashboard data and the store calendar.")
            item["text"]+=" ("+type(exc).__name__+")"
        return item

    with st.expander("Browse all 17 verified questions"):
        selected = st.selectbox("Question",list(chat.QUESTIONS),format_func=lambda i:chat.QUESTIONS[i]["label"],key="zippto_pick")
        run_selected = st.button("Show answer",key="zippto_show")
    a,b,c = st.columns(3)
    quick = None
    for dest,number,label in [(a,6,"Night vs day margin"),(b,12,"Free delivery lift"),(c,7,"Worst city")]:
        if dest.button(label, key=f"quick_{number}",use_container_width=True):
            quick=number
    if st.button("Clear conversation", key="zippto_clear"):
        history.clear()
    typed=st.chat_input("Ask a question or type Q1–Q17",key="zippto_prompt",max_chars=500)
    if run_selected or quick is not None:
        picked = chat.QUESTIONS[quick if quick is not None else selected]
        history.append(answer(picked["label"],picked))
    elif typed and typed.strip():
        with st.spinner("Checking the data…"):
            history.append(answer(typed.strip()))
    del history[:-10]
    if not history:
        with st.chat_message("assistant"):
            st.write("Try “Which city loses the most per night order?” or “What was the free delivery lift?”")
    for i,item in enumerate(history):
        with st.chat_message("user"):
            st.text(item["prompt"])
        with st.chat_message("assistant"):
            if "label" in item:
                st.caption("Answer scope · "+item["label"])
            st.write(item["text"])
            if "result" in item:
                df=item["result"]
                table(df, chat_result=True)
                with st.expander("View SQL"):
                    st.code(item["sql"], language="sql", wrap_lines=True)
                st.download_button("Download CSV",to_csv(df),f"zippto_answer_{i+1}.csv","text/csv",key=f"zippto_csv_{i}")

# Study-level pages never inherit filters on observed orders. Preserve widget
# values while the sidebar widgets are absent, including unfinished date ranges.
if st.session_state.page in ("Experiment", "Ask the data"):
    for key in list(st.session_state):
        if key.startswith("f_"):
            st.session_state[key] = st.session_state[key]


def load_inference(assigned, per):
    """Only show statistics when the rerun matches all live weekly rates."""
    path = ROOT / "experiment_results.json"
    if not path.exists():
        return None
    try:
        packet = json.loads(path.read_text(encoding="utf-8"))
        if packet["assigned"] != assigned:
            return None
        weekly = packet["weekly"]
        if len(weekly) != len(per):
            return None
        for (date, rates), row in zip(per.iterrows(), weekly):
            if pd.Timestamp(row["week"]) != date:
                return None
            for arm, field in [("free_delivery", "free"), ("control", "control")]:
                if not np.isclose(row[field], rates[arm], atol=1e-10, rtol=0):
                    return None
            if not all(np.isfinite(row[k]) for k in ("ci_low", "ci_high")):
                return None
        for metric in ("night_conv", "night_orders", "night_AOV", "night_cm", "day_orders"):
            row = packet["effects"][metric]
            if not all(np.isfinite(row[k]) for k in ("free", "control", "diff", "ci_low", "ci_high", "p")):
                return None
        for value in [packet["srm_p"], packet["city_p"], packet["balance"]["tenure"]["p"]]:
            if not np.isfinite(value):
                return None
        return packet
    except (KeyError, ValueError, TypeError, OSError, OverflowError):
        return None


def render_experiment():
    st.sidebar.caption("Both groups · all cities · eight launch weeks. Your order filters are saved for the other pages.")
    section("Free delivery vs control", "flask-conical")
    arms = ["free_delivery", "control"]
    try:
        groups = pd.read_csv(ROOT / "exp_users.csv").set_index("grp", verify_integrity=True)
        size = pd.to_numeric(groups.loc[arms, "users"], errors="raise")
        if not (np.isfinite(size) & (size > 0) & (size == size.round())).all():
            raise ValueError("Invalid assignment counts")
        assigned = size.astype(int).to_dict()
    except (ValueError, KeyError, OSError, TypeError, OverflowError):
        st.warning("Both assignment counts are required. Restore exp_users.csv to compare the groups.")
        return
    st.caption(f"28 Sep – 22 Nov 2026 · All cities · {assigned['free_delivery']:,} free and {assigned['control']:,} control users. Includes users with zero orders.")
    study = raw.loc[raw.post.eq(1) & raw.night.eq(1)]
    observed = study.groupby("grp").customer_id.nunique().reindex(arms, fill_value=0)
    if set(study.grp.unique()) != set(arms) or (observed > size).any():
        st.warning("The study needs complete data for both groups. Check the order export and assignment counts.")
        return
    weeks = pd.date_range("2026-09-28", periods=8, freq="7D", name="week")
    counts = study.groupby(["week", "grp"]).size().unstack(fill_value=0)
    if not counts.index.isin(weeks).all() or not weeks.isin(counts.index).all():
        st.warning("Expected eight complete study weeks. Check the export before comparing the groups.")
        return
    counts = counts.reindex(index=weeks, columns=arms, fill_value=0)
    per = counts.div(size, axis="columns")
    total = counts.sum() / size
    lift = 100 * (total["free_delivery"] / total["control"] - 1)
    per["lift"] = 100 * (per.free_delivery.div(per.control.where(per.control.gt(0))) - 1)
    packet = load_inference(assigned, per)
    a, b, c = st.columns(3)
    a.metric("Free delivery · night orders/user", f"{total['free_delivery']:.4f}")
    b.metric("₹25 control · night orders/user", f"{total['control']:.4f}")
    c.metric("Pooled lift", f"{lift:+.2f}%")
    if packet:
        effect = packet["effects"]["night_cm"]["diff"]
        volume_change = "rose" if lift > 0 else "fell" if lift < 0 else "changed"
        margin_change = "rose" if effect > 0 else "fell" if effect < 0 else "changed"
        st.markdown(f'<div class="insight"><b>With free delivery, night orders per assigned user {volume_change} by {abs(lift):.2f}%.</b> '
                    f'Night contribution per assigned user {margin_change} by ₹{abs(effect):.2f} before fixed store costs.</div>', unsafe_allow_html=True)

    a, b = st.columns(2)
    long = per[arms].rename(columns={"free_delivery":"Free", "control":"Control"}).reset_index()
    long = long.melt("week", var_name="Group", value_name="Orders per user")
    trend = px.line(long, x="week", y="Orders per user", color="Group", markers=True,
                    title="Night orders per assigned user", labels={"week":"Week starting"})
    valid = per.dropna(subset=["lift"]).reset_index()
    bars = px.bar(valid, x="week", y="lift", color="lift",
                  color_continuous_scale="Purples", title="Weekly lift in night orders (%)",
                  labels={"lift":"Lift (%)", "week":"Week starting"})
    bars.update_layout(coloraxis_showscale=False)
    if packet:
        intervals = packet["weekly"]
        bars.update_traces(error_y=dict(type="data", array=[(w["ci_high"]-w["ci_low"])/2 for w in intervals],
                                        color=T["muted"], thickness=1.25, width=4), textposition="outside")
    bars.update_traces(hovertemplate="%{x|%d %b} · %{y:+.2f}%<extra></extra>")
    for col, fig in ((a,trend), (b,bars)):
        fig.update_xaxes(tickmode="array", tickvals=list(weeks), ticktext=weeks.strftime("%d %b").tolist(), tickangle=-35)
        col.plotly_chart(style(fig, 370), width="stretch", theme=None)
    if len(valid) < len(weeks):
        st.caption("Weeks without control orders have no defined lift and are omitted from the bars.")
    if not packet:
        st.info("For confidence intervals, include the matching experiment_results.json from the study build.")
        return
    first, last = intervals[0], intervals[-1]
    st.caption(f"Weekly lift moved from {first['lift_pct']:+.1f}% to {last['lift_pct']:+.2f}%. "
               f"The final 95% interval spans {last['ci_low']:+.1f}% to {last['ci_high']:+.1f}%. "
               "These weekly intervals are descriptive. The test randomized the fee, so it cannot establish whether opening at night created a habit.")
    section("Impact of waiving the fee", "chart-column")
    rows = []
    for key, label, fmt, units in [
        ("night_conv", "Night conversion", ".2%", " pp"),
        ("night_orders", "Night orders / user", ".4f", ""),
        ("night_AOV", "Night AOV (₹)", ".2f", ""),
        ("night_cm", "Night contribution / user (₹)", ".2f", ""),
        ("day_orders", "Day orders / user", ".4f", ""),
    ]:
        r = packet["effects"][key]
        def delta(value):
            return (f"{value * 100:+.2f}" if units else format(value, "+"+fmt)) + units
        p = r["p"]
        rows.append([label, format(r["free"],fmt), format(r["control"],fmt), delta(r["diff"]),
                     f'{delta(r["ci_low"])} to {delta(r["ci_high"])}', "<0.001" if p < .001 else f"{p:.3f}"])
    table(pd.DataFrame(rows, columns=["Metric","Free","Control","Difference","95% CI for difference","p-value"]))
    st.caption("Differences are free minus control. pp means percentage points. Contribution excludes shared fixed costs. "
               "Intervals use assigned users as the independent observations. P-values are unadjusted.")
    with st.expander("Randomization and methods"):
        st.write(f"Assignment split p = {packet['srm_p']:.3f}. City mix p = {packet['city_p']:.3f}. "
                 f"Tenure differed by about three days (p = {packet['balance']['tenure']['p']:.3f}). "
                 "Pre-launch orders and GMV showed no clear imbalance. "
                 "The report uses Welch tests for means and the delta method for ratios such as AOV.")


if st.session_state.page == "Experiment":
    render_experiment()
    st.stop()

if st.session_state.page == "Ask the data":
    st.sidebar.caption("Full study · no order filters")
    render_chat()
    st.stop()

RESET = {"mode": "Since launch", "city": [], "band": [], "grp": [], "hrs": (0, 23), "q": ""}
for k_, v_ in RESET.items(): st.session_state.setdefault(f"f_{k_}", v_)
if st.sidebar.button("Reset filters", icon=":material/restart_alt:", use_container_width=True):
    for key in ("f_dates", "f_week"):
        st.session_state.pop(key, None)
    for k_, v_ in RESET.items(): st.session_state[f"f_{k_}"] = v_
    st.toast("Filters reset", icon="✅"); st.rerun()
lo, hi = raw.order_date.min().date(), raw.order_date.max().date(); launch = pd.Timestamp("2026-09-28").date()
mode = st.sidebar.selectbox("Period", ["Since launch", "All 16 weeks", "Single week", "Custom range"], key="f_mode")
if mode == "Custom range":
    r = st.sidebar.date_input("Date range", (launch, hi), min_value=lo, max_value=hi, key="f_dates")
    if not isinstance(r, (tuple, list)) or len(r) != 2:
        st.info("Select both dates to apply this range.")
        st.stop()
    start, end = r
elif mode == "Single week":
    weeks = pd.date_range(lo, hi, freq="W-MON").date.tolist()
    start = st.sidebar.selectbox("Week starting", weeks, index=weeks.index(launch), key="f_week",
                                 format_func=lambda day: day.strftime("%d %b %Y"))
    end = min(hi, start + pd.Timedelta(days=6))
else: start, end = (launch, hi) if mode == "Since launch" else (lo, hi)
sel = {}
for col, label in [("city", "City"), ("band", "Hour band"), ("grp", "Experiment group")]:
    sel[col] = st.sidebar.multiselect(label, sorted(raw[col].unique()), key=f"f_{col}")
hrs = st.sidebar.slider("Hour of day", 0, 23, key="f_hrs"); q = st.sidebar.text_input("Search order, customer or store ID", key="f_q").strip()

def apply(frame, s, e):
    f = frame[(frame.order_date >= pd.Timestamp(s)) & (frame.order_date <= pd.Timestamp(e)) & frame.hour.between(*hrs)]
    for col, v in sel.items():
        if v: f = f[f[col].isin(v)]
    if q: f = f[f.order_id.str.contains(q, case=False, regex=False, na=False) | f.customer_id.str.contains(q, case=False, regex=False, na=False) | f.store_id.str.contains(q, case=False, regex=False, na=False)]
    return f
d = apply(raw, start, end)
st.sidebar.caption(f"{len(d):,} of {len(raw):,} orders selected")
if d.empty: st.warning("No orders match these filters. Widen the date range or reset the filters."); st.stop()

def scheduled_nights():
    """Full fixed cost is meaningful only once per scheduled store and date."""
    calendar = pd.read_csv(ROOT / "store_nights.csv", parse_dates=["order_date"])
    dates = calendar.order_date.between(pd.Timestamp(start), pd.Timestamp(end))
    cities = sel["city"] or calendar.city.unique()
    return calendar.loc[dates & calendar.city.isin(cities)].copy()


partial_nights = bool(q or sel["grp"] or hrs[0] > 0 or hrs[1] < 3)
if partial_nights and d.night.eq(1).any():
    st.caption("For a partial night or customer selection, contribution includes only the selected orders’ share of store costs.")

# ---------- pages ----------
page = st.session_state.page
if page == "Overview":
    span = (end - start).days + 1
    prev = apply(raw, start - pd.Timedelta(days=span), start - pd.Timedelta(days=1)) if start - pd.Timedelta(days=span) >= lo else raw.iloc[0:0]
    # ---------- hero ----------
    banner = img64("hero_banner")
    if banner:   # custom Zippto banner artwork (replace assets/images/hero_banner.png to change it)
        st.markdown(f'<div class="herob"><img src="{banner}" alt="Zippto Night Owl: is the midnight rush worth it? 12 AM to 4 AM night delivery"></div>', unsafe_allow_html=True)
    else:
        st.markdown(f"""<div class="hero" style="background:linear-gradient(120deg,#2a1065,#5420A8 55%,#873BEB)">
    <div class="txt"><h1>Zippto Night Owl</h1><p class="hi">WELCOME BACK</p>
    <p>Does midnight to 4 AM delivery make money, and did free delivery build a habit? All times in IST, delivered orders only.</p></div></div>""", unsafe_allow_html=True)

    # ---------- KPI cards (animated counters in an isolated component) ----------
    k, kp = kpis(d), kpis(prev)
    SPEC = [("Orders", "orders", "package", "", "", 0, ACC["blue"]), ("GMV (₹ cr)", "gmv", "wallet", "₹", "", 2, ACC["good"]), ("AOV", "aov", "shopping-cart", "₹", "", 0, ACC["day"]),
            ("Margin / order", "cm", "trending-up", "₹", "", 1, ACC["night"]), ("Repeat rate", "repeat", "repeat", "", "%", 1, "#E5588A"), ("On-time", "ontime", "clock", "", "%", 1, "#0EA5C6")]
    cards = []
    for lab, key, ic, pre, suf, dec, col in SPEC:
        v = k[key] / (1e7 if key == "gmv" else 1); p = kp.get(key) if kp else None
        ch = None if not p else 100 * (k[key] - p) / abs(p)
        cards.append(dict(label=lab, value=v, pre=pre, suf=suf, dec=dec, color=col, svg=icon(ic, col, 22), change=ch))
    embed(f"""<style>
    *{{box-sizing:border-box;font-family:Inter,'Segoe UI',sans-serif}} body{{margin:0;background:transparent;overflow:hidden}} @media(max-width:560px){{.g{{grid-template-columns:repeat(2,1fr)}}}}
    .g{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}}
    .c{{background:{T['surface']};border:1px solid {T['line']};border-radius:16px;padding:14px 16px;box-shadow:0 6px 18px rgba(0,0,0,.14);
     opacity:0;transform:translateY(12px);animation:in .6s ease forwards;transition:transform .2s,box-shadow .2s}}
    .c:hover{{transform:translateY(-4px);box-shadow:0 14px 28px rgba(0,0,0,.28)}}
    .top{{display:flex;justify-content:space-between;align-items:center;color:{T['muted']};font-size:.74rem;letter-spacing:.05em;text-transform:uppercase}}
    .ic{{width:36px;height:36px;border-radius:10px;display:grid;place-items:center}}
    .v{{color:{T['ink']};font-size:1.7rem;font-weight:700;margin:8px 0 4px}} .d{{font-size:.78rem;font-weight:600}} .na{{color:{T['muted']};font-weight:400}}
    @keyframes in{{to{{opacity:1;transform:none}}}} @media (prefers-reduced-motion:reduce){{.c{{animation:none;opacity:1;transform:none}}}}
    </style><div class="g" id="g"></div><script>
    const C={json.dumps(cards)};const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
    const fmt=(v,d)=>v.toLocaleString('en-IN',{{minimumFractionDigits:d,maximumFractionDigits:d}});
    C.forEach((c,i)=>{{const e=document.createElement('div');e.className='c';e.style.animationDelay=(i*80)+'ms';
     let ch=c.change===null?'<span class="na">no earlier period</span>':`<span style="color:${{c.change>=0?'#16A34A':'#E5484D'}}">${{c.change>=0?'▲':'▼'}} ${{Math.abs(c.change).toFixed(1)}}%</span> <span class="na">vs previous</span>`;
     e.innerHTML=`<div class="top">${{c.label}}<div class="ic" style="background:${{c.color}}22">${{c.svg}}</div></div><div class="v">${{c.pre}}<span class="n">0</span>${{c.suf}}</div><div class="d">${{ch}}</div>`;
     document.getElementById('g').appendChild(e);const n=e.querySelector('.n');
     if(reduce){{n.textContent=fmt(c.value,c.dec);return}}
     const t0=performance.now();(function f(t){{const p=Math.min((t-t0)/1100,1),s=1-Math.pow(1-p,3);n.textContent=fmt(c.value*s,c.dec);if(p<1)requestAnimationFrame(f)}})(t0)}});
    </script>""", 300)

    st.caption("Repeat rate counts customers with two or more orders in the selection. Choose the night band for night repeat.")
    section("Orders and trends", "chart-line")
    metric = st.selectbox("Trend metric", ["Orders", "GMV (₹)", "Margin per order (₹)", "AOV (₹)"], key="trend")
    w = d.groupby(["week", "time"]).agg(Orders=("gmv", "size"), **{"GMV (₹)": ("gmv", "sum"), "Margin per order (₹)": ("cm", "mean"), "AOV (₹)": ("gmv", "mean")}).reset_index()
    a, b = st.columns([3, 2])
    a.plotly_chart(style(px.line(w, x="week", y=metric, color="time", markers=True, color_discrete_map=COL, title=f"Weekly {metric.lower()}", labels={"week": "Week starting"})), width="stretch", theme=None)
    s = d.groupby("band").size().reset_index(name="orders")
    pie = px.pie(s, names="band", values="orders", hole=.6, color="band", color_discrete_map=BANDC, title="Share of orders by hour band")
    pie.update_traces(textinfo="percent", textfont=dict(size=13, color="#fff"), pull=[.07 if x.startswith("1") else 0 for x in s.band], marker=dict(line=dict(color=T["surface"], width=3)), sort=False)
    pie.update_layout(annotations=[dict(text=f"{len(d):,}<br>orders", x=.5, y=.5, showarrow=False, font=dict(size=15, color=T["ink"]))])
    b.plotly_chart(style(pie), width="stretch", theme=None)
    a, b = st.columns(2)
    h = d.groupby(["hour", "time"]).size().reset_index(name="orders")
    a.plotly_chart(style(px.bar(h, x="hour", y="orders", color="time", color_discrete_map=COL, title="Orders by hour of day", labels={"hour": "Hour (IST)"})), width="stretch", theme=None)
    b.plotly_chart(style(px.histogram(d[d.gmv <= d.gmv.quantile(.99)], x="gmv", color="time", nbins=40, barmode="overlay", opacity=.7, color_discrete_map=COL, title="Order value distribution", labels={"gmv": "Order value (₹)"})), width="stretch", theme=None)
    section("Playback: orders by city, week by week", "truck")
    pb = d.groupby([d.week.dt.strftime("%d %b"), "city", "time"]).size().reset_index(name="orders").rename(columns={"week": "Week of"})
    order = d.groupby(d.week.dt.strftime("%d %b")).week.min().sort_values().index.tolist()
    fig = px.bar(pb, x="city", y="orders", color="time", barmode="group", animation_frame="Week of", category_orders={"Week of": order}, color_discrete_map=COL, range_y=[0, pb.orders.max() * 1.1], title="Press play to watch each week")
    st.plotly_chart(style(fig, 420), width="stretch", theme=None)
    with st.expander("Night vs day side by side"): table(pd.DataFrame({n: kpis(g) for n, g in d.groupby("time")}).T.round(2), 160, True)

elif page == "Unit economics":
    section("Contribution margin", "wallet")
    st.caption("Margin = 22% × (GMV − discount) + delivery fee − rider − ₹7 packing − night store cost (₹2,300 per store-night).")
    hm = d.pivot_table(index="city", columns="band", values="cm", aggfunc="mean").round(1)
    st.plotly_chart(style(px.imshow(hm, text_auto=True, aspect="auto", color_continuous_scale="RdYlGn", color_continuous_midpoint=0, title="Margin per order by city and hour band (₹)", labels=dict(color="₹ / order")), 330), width="stretch", theme=None)
    n = d[d.night == 1]; a, b = st.columns(2)
    if n.empty: a.info("No night orders in this selection.")
    else:
        g = n.groupby("city").cm.mean().sort_values().reset_index()
        a.plotly_chart(style(px.bar(g, x="cm", y="city", orientation="h", text_auto=".1f", color="cm", color_continuous_scale="RdYlGn", color_continuous_midpoint=0, title="Margin per night order by city (₹)", labels={"cm": "₹ per order", "city": ""})), width="stretch", theme=None)
        if partial_nights:
            b.markdown("#### Selected orders")
            b.metric("Night orders", f"{len(n):,}")
            b.metric("Contribution per order", f"₹{n.cm.mean():+.2f}")
            b.caption("Break-even requires all orders during 00:00–04:00. Clear group and ID filters and include all four night hours.")
        else:
            calendar = scheduled_nights()
            total_orders = calendar.orders.sum()
            earned = calendar.variable_margin.sum() / total_orders if total_orders else 0
            actual = calendar.orders.mean()
            b.markdown("#### Break-even")
            if calendar.empty or not total_orders:
                b.info("No matching store-nights with deliveries.")
            else:
                b.metric("Earned per night order before store cost", f"₹{earned:.1f}")
                needed = int(np.ceil(calendar.fixed_cost.mean()/earned)) if earned > 0 else None
                b.metric("Orders a store needs per night", str(needed) if needed else "Unreachable")
                delta = f"{actual - needed:+.0f} vs break-even" if needed else None
                actual_card = b.container(key="break_even_actual")
                actual_card.metric("Actual orders per store-night", f"{actual:.0f}", delta)
    with st.expander("Margin build-up (₹ per order)"): table(d.groupby("time").agg(net_revenue=("net_rev", "mean"), after_rider_packing=("var_cm", "mean"), after_store_cost=("cm", "mean")).round(1), 160, True)

elif page == "Cities & stores":
    section("Where night delivery pays", "map-pin")
    n = d[d.night == 1]
    if n.empty: st.info("No night orders in this selection.")
    else:
        cg = n.groupby("city").agg(orders=("gmv", "size"), margin=("cm", "mean")).reset_index(); cg["lat"] = cg.city.map(lambda c_: CITIES[c_][0]); cg["lon"] = cg.city.map(lambda c_: CITIES[c_][1])
        a, b = st.columns([3, 2])
        mp = px.scatter_geo(cg, lat="lat", lon="lon", size="orders", color="margin", hover_name="city", color_continuous_scale="RdYlGn", color_continuous_midpoint=0, size_max=45, title="Night orders (size) and margin per order (colour)", scope="asia")
        mp.update_geos(fitbounds="locations", showcountries=True, countrycolor=T["line"], landcolor=T["surface"], bgcolor="rgba(0,0,0,0)", showocean=False); a.plotly_chart(style(mp, 420), width="stretch", theme=None)
        if partial_nights:
            sn = n.groupby(["store_id", "city", "order_date"], as_index=False).agg(orders=("gmv","size"), profit=("cm","sum"))
            st.caption("Store averages cover nights with matching orders. Each selected order retains its original allocation of fixed costs.")
        else:
            sn = scheduled_nights().rename(columns={"contribution":"profit"})
        s = sn.groupby(["store_id", "city"]).agg(orders_per_night=("orders", "mean"), profit_per_night=("profit", "mean")).reset_index()
        with b:
            short = s.sort_values("profit_per_night").rename(columns={"store_id":"Store","city":"City","orders_per_night":"Orders/night","profit_per_night":"CM/night (₹)"})
            table(short.round(1), 420)
        fig = px.scatter(s, x="orders_per_night", y="profit_per_night", color="city", size="orders_per_night", hover_name="store_id", title="Orders and contribution per store-night (₹)", labels={"orders_per_night": "Orders per night", "profit_per_night": "Contribution per night (₹)"})
        fig.add_hline(y=0, line_dash="dash", line_color=T["muted"]); st.plotly_chart(style(fig, 400), width="stretch", theme=None)
        st.plotly_chart(style(px.sunburst(n, path=["city", "store_id"], values="gmv", color="cm", color_continuous_scale="RdYlGn", color_continuous_midpoint=0, title="Night GMV by store · choose a city to drill down"), 480), width="stretch", theme=None)

else:
    section("Insights", "chart-column")
    n, dy = d[d.night == 1], d[d.night == 0]
    if len(n):
        wc = n.groupby("city").cm.mean().sort_values()
        msg = f"Night contribution per order is ₹{n.cm.mean():+.2f} after allocated store costs."
        if len(dy):
            msg += f" Day contribution is ₹{dy.cm.mean():+.2f} per order."
        if len(wc)>1:
            msg += f" Lowest is {wc.index[0]} (₹{wc.iloc[0]:+.2f}). Highest is {wc.index[-1]} (₹{wc.iloc[-1]:+.2f})."
        st.markdown(f'<div class="insight">{msg}</div>', unsafe_allow_html=True)
    else:
        st.info("No night orders in this selection.")
    if start == launch and end == hi and not any(sel.values()) and not q and hrs == (0,23):
        st.markdown('<div class="insight"><b>Eight-week recommendation</b> · End the blanket waiver. Retain paid nights in Bengaluru, test Mumbai for four weeks and evaluate consolidation in Gurugram and Hyderabad.</div>', unsafe_allow_html=True)
    section("Order-level data", "table")
    cols = st.multiselect("Columns", list(d.columns), default=["order_id", "order_date", "city", "band", "grp", "gmv", "cm", "on_time"]); show = d[cols or ["order_id"]]
    table(show.head(1000), 460); st.caption(f"Showing {min(len(show),1000):,} of {len(show):,} rows.")
    st.download_button("Download filtered data (CSV)", to_csv(show), "zippto_filtered_orders.csv", "text/csv", icon=":material/download:", on_click=lambda: st.toast("Download started", icon="✅"))
