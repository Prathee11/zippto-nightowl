"""Zippto Night Owl: premium analytics dashboard.  Run: streamlit run app.py"""
import base64, json, pathlib, time
import numpy as np, pandas as pd, plotly.express as px, plotly.graph_objects as go
import streamlit as st, streamlit.components.v1 as components
embed = (lambda html, height: st.iframe(html, height=height)) if hasattr(st, 'iframe') else (lambda html, height: components.html(html, height=height))

st.set_page_config(page_title="Zippto Night Owl", page_icon="🌙", layout="wide")
ROOT = pathlib.Path(__file__).parent; ASSETS = ROOT / "assets"
USERS = {"free_delivery": 21098, "control": 20902}; STORE_COST = 2300
CITIES = {"Bengaluru": (12.97, 77.59), "Mumbai": (19.07, 72.88), "Gurugram": (28.46, 77.03), "Hyderabad": (17.38, 78.48)}
THEMES = {
    "dark": dict(bg="#0B1020", surface="#151C36", surface2="#1B2444", line="#2B3A67", ink="#F1F5FF", muted="#C1CAE1", tpl="plotly_dark", grid="#1f2a4d"),
    "light": dict(bg="#F7F4FC", surface="#FFFFFF", surface2="#EFE9FB", line="#D9CFEF", ink="#211735", muted="#514963", tpl="plotly_white", grid="#E6EAF4")}
ACC = dict(night="#7C5CFF", day="#FFB020", good="#16A34A", bad="#E5484D", blue="#3B82F6")

# ---------- helpers ----------
ICONS = {'moon': '<svg class="lucide lucide-moon" xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" > <path d="M20.985 12.486a9 9 0 1 1-9.473-9.472c.405-.022.617.46.402.803a6 6 0 0 0 8.268 8.268c.344-.215.825-.004.803.401" /> </svg>', 'package': '<svg class="lucide lucide-package" xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" > <path d="M11 21.73a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73z" /> <path d="M12 22V12" /> <polyline points="3.29 7 12 12 20.71 7" /> <path d="m7.5 4.27 9 5.15" /> </svg>', 'wallet': '<svg class="lucide lucide-wallet" xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" s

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
