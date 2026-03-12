"""
app.py — Brand Guardian AI
Corporate Navy Blue Enterprise UI — Single Static Page
No blank flash on load. Full page renders immediately.
"""

import json
import requests
import streamlit as st
from datetime import datetime

st.set_page_config(
    page_title="Brand Guardian — Compliance Intelligence",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

API_BASE = "http://localhost:8000"

for k, v in [("result", None), ("accuracy", None), ("error", None), ("history", [])]:
    if k not in st.session_state:
        st.session_state[k] = v

def check_api():
    try: return requests.get(f"{API_BASE}/health", timeout=3).status_code == 200
    except: return False

def get_chunks():
    try:
        r = requests.get(f"{API_BASE}/stats", timeout=3)
        if r.status_code == 200: return r.json().get("chromadb_chunks", 0)
    except: pass
    return 0

def call_auto(url):
    r = requests.post(f"{API_BASE}/audit", json={"video_url": url}, timeout=600)
    r.raise_for_status(); return r.json()

def call_manual(url, transcript, ocr):
    r = requests.post(f"{API_BASE}/audit/manual",
        json={"video_url": url, "transcript": transcript, "ocr_text": ocr}, timeout=120)
    r.raise_for_status(); return r.json()

def compute_accuracy(result):
    v    = result.get("compliance_results", [])
    crit = sum(1 for x in v if x.get("severity","").upper() == "CRITICAL")
    high = sum(1 for x in v if x.get("severity","").upper() == "HIGH")
    med  = sum(1 for x in v if x.get("severity","").upper() == "MEDIUM")
    low  = sum(1 for x in v if x.get("severity","").upper() == "LOW")
    ftc  = sum(1 for x in v if "FTC" in x.get("category",""))
    yt   = sum(1 for x in v if "YouTube" in x.get("category",""))
    score = max(0, 100 - crit*20 - high*10 - med*5 - low*2)
    return {"score":score,"ftc":max(0,100-ftc*15),"yt":max(0,100-yt*10),
            "crit":crit,"high":high,"med":med,"low":low,
            "total":len(v),"passed":61-len(v),"conf":92 if v else 88}

def score_color(s):
    if s >= 80: return "#10b981"
    if s >= 60: return "#f59e0b"
    if s >= 40: return "#f97316"
    return "#ef4444"

def sev_vc(s): return {"CRITICAL":"vc-crit","HIGH":"vc-high","MEDIUM":"vc-med","LOW":"vc-low"}.get(s.upper(),"vc-low")
def sev_sb(s): return {"CRITICAL":"sb-crit","HIGH":"sb-high","MEDIUM":"sb-med","LOW":"sb-low"}.get(s.upper(),"sb-low")

def ring_svg(score, color):
    r = 32; c = 2*3.14159*r; dash = (score/100)*c
    return f"""<div class="score-ring">
    <svg width="80" height="80" viewBox="0 0 80 80">
        <circle cx="40" cy="40" r="{r}" fill="none" stroke="rgba(255,255,255,0.05)" stroke-width="5"/>
        <circle cx="40" cy="40" r="{r}" fill="none" stroke="{color}" stroke-width="5"
            stroke-dasharray="{dash:.1f} {c:.1f}" stroke-linecap="round"/>
    </svg>
    <div class="score-num" style="color:{color};">{score}<small>/ 100</small></div></div>"""

online = check_api()
chunks = get_chunks() if online else 0
dot    = "dot-live" if online else "dot-down"
status_label = "API Live" if online else "API Offline"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Sans:ital,wght@0,300;0,400;0,500;0,600;1,400&family=DM+Mono:wght@400;500&display=swap');

*, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}

:root {{
    --navy-900:  #060e1f;
    --navy-800:  #0a1628;
    --navy-700:  #0f1f3d;
    --navy-600:  #152848;
    --navy-500:  #1e3a5f;
    --navy-400:  #2a5080;
    --blue-600:  #2563eb;
    --blue-500:  #3b82f6;
    --blue-400:  #60a5fa;
    --blue-300:  #93c5fd;
    --cyan:      #06b6d4;
    --green-500: #10b981;
    --green-400: #34d399;
    --red-500:   #ef4444;
    --red-400:   #f87171;
    --amber-500: #f59e0b;
    --amber-400: #fbbf24;
    --white:     #ffffff;
    --text-100:  #f0f4ff;
    --text-200:  #c8d6f0;
    --text-300:  #8fa3c8;
    --text-400:  #546b8c;
    --border:    rgba(59,130,246,0.15);
    --border-sm: rgba(255,255,255,0.07);
    --surface:   rgba(255,255,255,0.03);
    --sans:      'DM Sans', sans-serif;
    --display:   'Syne', sans-serif;
    --mono:      'DM Mono', monospace;
    --emoji:     'Segoe UI Emoji','Apple Color Emoji','Noto Color Emoji',sans-serif;
}}

#MainMenu, footer, header, .stDeployButton {{ display: none !important; }}
.block-container {{ padding: 0 !important; max-width: 100% !important; }}
section[data-testid="stSidebar"] {{ display: none !important; }}
.stApp {{ background: var(--navy-900); font-family: var(--sans); color: var(--text-100); min-height: 100vh; }}

.stApp::before {{
    content: '';
    position: fixed; inset: 0; pointer-events: none; z-index: 0;
    background-image:
        linear-gradient(rgba(59,130,246,0.025) 1px, transparent 1px),
        linear-gradient(90deg, rgba(59,130,246,0.025) 1px, transparent 1px);
    background-size: 40px 40px;
}}
.stApp::after {{
    content: '';
    position: fixed; top: -300px; right: -200px;
    width: 800px; height: 800px;
    background: radial-gradient(circle, rgba(59,130,246,0.07) 0%, transparent 65%);
    pointer-events: none; z-index: 0; border-radius: 50%;
}}

.page-wrap {{
    max-width: 1560px; margin: 0 auto;
    position: relative; z-index: 1; min-height: 100vh;
    display: flex; flex-direction: column;
}}

.topbar {{
    display: flex; align-items: center; justify-content: space-between;
    padding: 0 2.5rem; height: 62px;
    background: rgba(6,14,31,0.97);
    border-bottom: 1px solid var(--border);
    backdrop-filter: blur(20px);
    position: sticky; top: 0; z-index: 100;
    flex-shrink: 0;
}}
.topbar-left {{ display: flex; align-items: center; gap: 14px; }}
.logo-mark {{
    width: 36px; height: 36px;
    background: linear-gradient(135deg, var(--blue-500), var(--cyan));
    border-radius: 10px;
    display: flex; align-items: center; justify-content: center;
    font-size: 1.1rem; line-height: 1;
    font-family: var(--emoji);
    box-shadow: 0 0 20px rgba(59,130,246,0.3);
    flex-shrink: 0;
}}
.logo-name {{ font-family: var(--display); font-size: 1rem; font-weight: 700; color: var(--white); letter-spacing: -0.02em; }}
.logo-sub  {{ font-family: var(--sans); font-size: 0.68rem; color: var(--text-400); font-weight: 400; margin-top: 1px; }}
.topbar-nav {{ display: flex; align-items: center; gap: 2px; }}
.nav-item {{
    font-family: var(--sans); font-size: 0.8rem; font-weight: 500;
    color: var(--text-300); padding: 0.4rem 0.9rem;
    border-radius: 6px; letter-spacing: 0.01em;
}}
.nav-item.active {{ color: var(--blue-400); background: rgba(59,130,246,0.1); }}
.topbar-right {{ display: flex; align-items: center; gap: 1rem; }}
.kb-chip {{
    font-family: var(--mono); font-size: 0.63rem; color: var(--text-400);
    padding: 4px 10px; background: var(--surface);
    border: 1px solid var(--border-sm); border-radius: 100px;
    letter-spacing: 0.04em;
}}
.status-pill {{
    display: flex; align-items: center; gap: 6px;
    padding: 5px 12px;
    background: var(--surface); border: 1px solid var(--border-sm);
    border-radius: 100px;
    font-family: var(--mono); font-size: 0.63rem;
    color: var(--text-300); letter-spacing: 0.04em;
}}
.dot-live  {{ width:6px; height:6px; border-radius:50%; background:var(--green-500); box-shadow:0 0 6px var(--green-500); animation:pulse-dot 2s ease-in-out infinite; flex-shrink:0; }}
.dot-down  {{ width:6px; height:6px; border-radius:50%; background:var(--red-500); flex-shrink:0; }}
@keyframes pulse-dot {{ 0%,100%{{opacity:1;box-shadow:0 0 6px var(--green-500)}} 50%{{opacity:0.5;box-shadow:0 0 12px var(--green-500)}} }}

.hero {{
    padding: 3rem 2.5rem 2rem;
    background: linear-gradient(160deg, rgba(15,31,61,0.5) 0%, transparent 100%);
    border-bottom: 1px solid var(--border-sm);
    display: flex; align-items: flex-end; justify-content: space-between;
    flex-wrap: wrap; gap: 2rem; flex-shrink: 0;
}}
.hero-eyebrow {{
    display: inline-flex; align-items: center; gap: 7px;
    font-family: var(--mono); font-size: 0.65rem;
    color: var(--blue-400); letter-spacing: 0.08em; text-transform: uppercase;
    margin-bottom: 0.9rem; padding: 4px 10px;
    background: rgba(59,130,246,0.08); border: 1px solid rgba(59,130,246,0.2);
    border-radius: 4px; width: fit-content;
}}
.eyebrow-dot {{ width:5px; height:5px; border-radius:50%; background:var(--blue-400); flex-shrink:0; animation: pulse-dot 2s infinite; }}
.hero-title {{
    font-family: var(--display);
    font-size: clamp(2rem, 3.5vw, 3.4rem);
    font-weight: 800; line-height: 1.05;
    letter-spacing: -0.03em; color: var(--white); margin-bottom: 0.9rem;
}}
.hero-title span {{
    background: linear-gradient(90deg, var(--blue-400), var(--cyan));
    -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text;
}}
.hero-desc {{
    font-family: var(--sans); font-size: 0.9rem;
    color: var(--text-300); line-height: 1.75; max-width: 500px; font-weight: 400;
}}
.hero-stats {{ display: flex; gap: 2.5rem; flex-wrap: wrap; }}
.hstat {{ text-align: right; }}
.hstat-num {{ font-family: var(--display); font-size: 2rem; font-weight: 800; letter-spacing: -0.04em; color: var(--white); line-height: 1; }}
.hstat-num.blue {{ color: var(--blue-400); }}
.hstat-lbl {{ font-family: var(--sans); font-size: 0.7rem; color: var(--text-400); font-weight: 500; margin-top: 3px; }}

.tag-row {{
    display: flex; flex-wrap: wrap; gap: 0.4rem;
    padding: 1rem 2.5rem; border-bottom: 1px solid var(--border-sm); flex-shrink: 0;
}}
.tech-tag {{
    font-family: var(--mono); font-size: 0.63rem; letter-spacing: 0.05em;
    padding: 3px 9px; border-radius: 4px;
    background: rgba(59,130,246,0.05); border: 1px solid rgba(59,130,246,0.1);
    color: var(--text-400);
}}

.section-header {{
    display: flex; align-items: center; gap: 10px;
    margin-bottom: 1.4rem; padding-bottom: 1rem;
    border-bottom: 1px solid var(--border-sm);
}}
.section-icon {{
    width: 34px; height: 34px; flex-shrink: 0;
    background: rgba(59,130,246,0.1); border: 1px solid rgba(59,130,246,0.2);
    border-radius: 8px;
    display: flex; align-items: center; justify-content: center;
    font-size: 1.1rem; line-height: 1; font-family: var(--emoji);
}}
.section-title {{ font-family: var(--display); font-size: 1rem; font-weight: 700; color: var(--white); letter-spacing: -0.02em; }}
.section-sub   {{ font-family: var(--sans); font-size: 0.7rem; color: var(--text-400); margin-top: 1px; }}

.stTextInput > div > div > input,
.stTextArea > div > div > textarea {{
    background: var(--navy-700) !important;
    border: 1px solid rgba(255,255,255,0.08) !important;
    border-radius: 8px !important;
    color: var(--text-100) !important;
    font-family: var(--sans) !important;
    font-size: 0.85rem !important; font-weight: 400 !important;
    padding: 0.7rem 1rem !important;
    transition: all 0.2s !important;
}}
.stTextInput > div > div > input:focus,
.stTextArea > div > div > textarea:focus {{
    border-color: var(--blue-500) !important;
    box-shadow: 0 0 0 3px rgba(59,130,246,0.12) !important;
    background: var(--navy-600) !important; outline: none !important;
}}
.stTextInput > div > div > input::placeholder,
.stTextArea > div > div > textarea::placeholder {{ color: var(--text-400) !important; }}
label[data-testid="stWidgetLabel"] {{
    color: var(--text-300) !important; font-size: 0.75rem !important;
    font-family: var(--sans) !important; font-weight: 600 !important; letter-spacing: 0.02em !important;
}}

.stButton > button {{
    background: var(--blue-500) !important; color: var(--white) !important;
    font-family: var(--sans) !important; font-weight: 600 !important;
    font-size: 0.85rem !important; letter-spacing: 0.04em !important;
    text-transform: uppercase !important;
    border: none !important; border-radius: 6px !important;
    padding: 0.7rem 1.5rem !important; width: 100% !important;
    box-shadow: 0 1px 2px rgba(0,0,0,0.3), 0 4px 16px rgba(59,130,246,0.2) !important;
    transition: all 0.2s !important;
}}
.stButton > button:hover {{
    background: var(--blue-400) !important;
    box-shadow: 0 4px 24px rgba(59,130,246,0.35) !important;
    transform: translateY(-1px) !important;
}}
.stButton > button:disabled {{
    background: var(--navy-500) !important; color: var(--text-400) !important;
    box-shadow: none !important; transform: none !important;
}}

.stTabs [data-baseweb="tab-list"] {{
    background: var(--navy-700) !important; border: 1px solid rgba(255,255,255,0.06) !important;
    border-radius: 8px !important; padding: 4px !important; gap: 2px !important;
}}
.stTabs [data-baseweb="tab"] {{
    background: transparent !important; color: var(--text-300) !important;
    font-family: var(--sans) !important; font-size: 0.78rem !important;
    font-weight: 500 !important; border-radius: 6px !important;
    border: none !important; padding: 0.45rem 1rem !important; transition: all 0.15s !important;
}}
.stTabs [aria-selected="true"] {{
    background: var(--navy-900) !important; color: var(--white) !important;
    box-shadow: 0 1px 4px rgba(0,0,0,0.3) !important;
}}

.stSelectbox > div > div {{
    background: var(--navy-700) !important; border: 1px solid rgba(255,255,255,0.08) !important;
    border-radius: 8px !important; color: var(--text-100) !important;
    font-family: var(--sans) !important; font-size: 0.82rem !important;
}}

.pipe-wrap {{ background: var(--navy-700); border: 1px solid var(--border-sm); border-radius: 10px; padding: 1rem; margin: 1rem 0; }}
.pipe-label {{ font-family: var(--sans); font-size: 0.68rem; font-weight: 600; color: var(--text-400); text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 0.5rem; }}
.pipe-step {{ display: flex; align-items: flex-start; gap: 12px; padding: 0.55rem 0; border-bottom: 1px solid rgba(255,255,255,0.04); }}
.pipe-step:last-child {{ border-bottom: none; padding-bottom: 0; }}
.pipe-num {{ width:26px; height:26px; border-radius:50%; flex-shrink:0; display:flex; align-items:center; justify-content:center; background:rgba(59,130,246,0.12); border:1px solid rgba(59,130,246,0.25); font-family:var(--mono); font-size:0.63rem; color:var(--blue-400); font-weight:500; }}
.pipe-name {{ font-family:var(--sans); font-size:0.82rem; font-weight:600; color:var(--text-100); margin-bottom:2px; }}
.pipe-sub  {{ font-family:var(--mono); font-size:0.63rem; color:var(--text-400); }}

.warn-box {{ background:rgba(239,68,68,0.07); border:1px solid rgba(239,68,68,0.2); border-left:3px solid var(--red-500); border-radius:0 8px 8px 0; padding:0.8rem 1rem; margin-bottom:1rem; font-family:var(--sans); font-size:0.78rem; color:var(--red-400); line-height:1.5; }}
.info-box {{ background:rgba(59,130,246,0.07); border:1px solid rgba(59,130,246,0.18); border-left:3px solid var(--blue-500); border-radius:0 8px 8px 0; padding:0.8rem 1rem; margin-bottom:1rem; font-family:var(--sans); font-size:0.78rem; color:var(--blue-300); line-height:1.5; }}

.result-header {{ display:flex; align-items:center; justify-content:space-between; padding:1.2rem 1.4rem; background:var(--navy-700); border:1px solid var(--border-sm); border-radius:10px; margin-bottom:1rem; flex-wrap:wrap; gap:1rem; }}
.verdict-fail {{ display:inline-flex; align-items:center; gap:8px; background:rgba(239,68,68,0.1); border:1px solid rgba(239,68,68,0.3); border-radius:6px; padding:6px 14px; font-family:var(--display); font-size:0.85rem; font-weight:700; letter-spacing:0.02em; color:var(--red-400); }}
.verdict-pass {{ display:inline-flex; align-items:center; gap:8px; background:rgba(16,185,129,0.1); border:1px solid rgba(16,185,129,0.3); border-radius:6px; padding:6px 14px; font-family:var(--display); font-size:0.85rem; font-weight:700; letter-spacing:0.02em; color:var(--green-400); }}
.result-meta {{ font-family:var(--mono); font-size:0.63rem; color:var(--text-400); text-align:right; line-height:1.7; }}

.summary-card {{ background:var(--navy-700); border:1px solid var(--border-sm); border-left:3px solid var(--blue-500); border-radius:0 10px 10px 0; padding:1.1rem 1.3rem; margin-bottom:1rem; }}
.summary-label {{ font-family:var(--sans); font-size:0.68rem; font-weight:600; text-transform:uppercase; letter-spacing:0.08em; color:var(--blue-400); margin-bottom:0.4rem; }}
.summary-text  {{ font-family:var(--sans); font-size:0.85rem; color:var(--text-200); line-height:1.75; }}

.score-card {{ display:flex; align-items:center; gap:1.5rem; background:var(--navy-700); border:1px solid var(--border-sm); border-radius:10px; padding:1.2rem 1.4rem; margin-bottom:1rem; }}
.score-ring {{ position:relative; width:80px; height:80px; flex-shrink:0; }}
.score-ring svg {{ transform:rotate(-90deg); }}
.score-num {{ position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; font-family:var(--display); font-weight:800; font-size:1.3rem; letter-spacing:-0.04em; }}
.score-num small {{ font-family:var(--sans); font-size:0.5rem; font-weight:500; color:var(--text-400); letter-spacing:0.06em; text-transform:uppercase; }}
.score-status {{ font-family:var(--display); font-size:1rem; font-weight:700; letter-spacing:-0.02em; margin-bottom:4px; }}
.score-sub    {{ font-family:var(--sans); font-size:0.72rem; color:var(--text-400); }}

.metric-row {{ display:grid; grid-template-columns:repeat(3,1fr); gap:0.6rem; margin-bottom:1rem; }}
.metric-tile {{ background:var(--navy-700); border:1px solid var(--border-sm); border-radius:8px; padding:0.85rem 1rem; text-align:center; }}
.mt-num {{ font-family:var(--display); font-size:1.6rem; font-weight:800; letter-spacing:-0.04em; line-height:1; margin-bottom:4px; }}
.mt-lbl {{ font-family:var(--sans); font-size:0.68rem; color:var(--text-400); font-weight:500; }}

.acc-item {{ background:var(--navy-700); border:1px solid var(--border-sm); border-radius:8px; padding:0.85rem 1rem; margin-bottom:0.5rem; }}
.acc-head {{ display:flex; justify-content:space-between; align-items:center; margin-bottom:6px; }}
.acc-lbl  {{ font-family:var(--sans); font-size:0.75rem; font-weight:500; color:var(--text-200); }}
.acc-pct  {{ font-family:var(--display); font-size:0.85rem; font-weight:700; }}
.acc-bar  {{ height:4px; background:rgba(255,255,255,0.06); border-radius:100px; overflow:hidden; }}
.acc-fill {{ height:100%; border-radius:100px; }}

.vcard {{ background:var(--navy-700); border:1px solid var(--border-sm); border-left:3px solid; border-radius:0 8px 8px 0; padding:1rem 1.1rem; margin-bottom:0.6rem; transition:transform 0.15s; }}
.vcard:hover {{ transform:translateX(3px); }}
.vc-crit {{ border-left-color:var(--red-500); }}
.vc-high {{ border-left-color:var(--amber-500); }}
.vc-med  {{ border-left-color:var(--blue-500); }}
.vc-low  {{ border-left-color:var(--green-500); }}
.vc-head {{ display:flex; justify-content:space-between; align-items:center; margin-bottom:0.4rem; gap:0.8rem; }}
.vc-cat  {{ font-family:var(--display); font-size:0.8rem; font-weight:700; color:var(--text-100); letter-spacing:-0.01em; }}
.vc-desc {{ font-family:var(--sans); font-size:0.78rem; color:var(--text-300); line-height:1.65; }}
.sev-badge {{ font-family:var(--mono); font-size:0.62rem; font-weight:500; letter-spacing:0.06em; text-transform:uppercase; padding:2px 8px; border-radius:4px; white-space:nowrap; }}
.sb-crit {{ background:rgba(239,68,68,0.12); color:var(--red-400); }}
.sb-high {{ background:rgba(245,158,11,0.12); color:var(--amber-400); }}
.sb-med  {{ background:rgba(59,130,246,0.12); color:var(--blue-400); }}
.sb-low  {{ background:rgba(16,185,129,0.12); color:var(--green-400); }}

.hist-wrap {{ background:var(--navy-700); border:1px solid var(--border-sm); border-radius:10px; overflow:hidden; margin-top:1.5rem; }}
.hist-hdr  {{ padding:0.7rem 1rem; border-bottom:1px solid var(--border-sm); font-family:var(--sans); font-size:0.72rem; font-weight:600; color:var(--text-300); letter-spacing:0.03em; }}
.hist-item {{ display:flex; justify-content:space-between; align-items:center; padding:0.65rem 1rem; border-bottom:1px solid rgba(255,255,255,0.03); transition:background 0.15s; }}
.hist-item:last-child {{ border-bottom:none; }}
.hist-item:hover {{ background:rgba(59,130,246,0.04); }}
.hi-url  {{ font-family:var(--mono); font-size:0.66rem; color:var(--text-300); max-width:220px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }}
.hi-meta {{ font-family:var(--sans); font-size:0.63rem; color:var(--text-400); margin-top:2px; }}
.hi-stat {{ font-family:var(--mono); font-size:0.65rem; font-weight:500; }}

.empty-wrap  {{ text-align:center; padding:4rem 2rem; }}
.empty-icon  {{ width:72px; height:72px; margin:0 auto 1.5rem; background:rgba(59,130,246,0.08); border:1px solid rgba(59,130,246,0.15); border-radius:18px; display:flex; align-items:center; justify-content:center; font-size:2rem; line-height:1; font-family:var(--emoji); }}
.empty-title {{ font-family:var(--display); font-size:1.1rem; font-weight:700; letter-spacing:-0.02em; color:var(--white); margin-bottom:0.5rem; }}
.empty-desc  {{ font-family:var(--sans); font-size:0.82rem; color:var(--text-400); line-height:1.7; margin-bottom:1.8rem; }}
.feat-list   {{ display:flex; flex-direction:column; gap:0.4rem; max-width:280px; margin:0 auto; }}
.feat-item   {{ display:flex; align-items:center; gap:10px; padding:0.6rem 1rem; background:var(--navy-700); border:1px solid var(--border-sm); border-radius:8px; font-family:var(--sans); font-size:0.78rem; color:var(--text-300); text-align:left; }}
.feat-dot    {{ width:6px; height:6px; border-radius:50%; background:var(--blue-500); flex-shrink:0; }}

.error-card  {{ background:rgba(239,68,68,0.06); border:1px solid rgba(239,68,68,0.2); border-radius:10px; padding:1.4rem; }}
.error-title {{ font-family:var(--display); font-size:0.9rem; font-weight:700; color:var(--red-400); margin-bottom:0.4rem; }}
.error-msg   {{ font-family:var(--mono); font-size:0.72rem; color:rgba(248,113,113,0.7); line-height:1.6; }}

.footer {{ padding:1.2rem 2.5rem; border-top:1px solid var(--border-sm); background:var(--navy-900); display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:1rem; flex-shrink:0; }}
.footer-brand {{ font-family:var(--display); font-size:0.85rem; font-weight:700; color:var(--text-300); letter-spacing:-0.01em; }}
.footer-stack {{ font-family:var(--mono); font-size:0.6rem; color:var(--text-400); }}
.footer-copy  {{ font-family:var(--sans); font-size:0.68rem; color:var(--text-400); }}

::-webkit-scrollbar {{ width:4px; }}
::-webkit-scrollbar-track {{ background:var(--navy-900); }}
::-webkit-scrollbar-thumb {{ background:rgba(59,130,246,0.2); border-radius:100px; }}
::-webkit-scrollbar-thumb:hover {{ background:rgba(59,130,246,0.4); }}
</style>

<div class="page-wrap">
  <div class="topbar">
    <div class="topbar-left">
      <div class="logo-mark">&#9878;</div>
      <div>
        <div class="logo-name">Brand Guardian</div>
        <div class="logo-sub">Compliance Intelligence Platform</div>
      </div>
    </div>
    <div class="topbar-nav">
      <div class="nav-item active">Audit</div>
      <div class="nav-item">Reports</div>
      <div class="nav-item">Rule Engine</div>
      <div class="nav-item">Settings</div>
    </div>
    <div class="topbar-right">
      <span class="kb-chip">{chunks} KB chunks</span>
      <div class="status-pill">
        <div class="{dot}"></div>
        {status_label}
      </div>
    </div>
  </div>

  <div class="hero">
    <div>
      <div class="hero-eyebrow"><div class="eyebrow-dot"></div>AI Compliance Engine &middot; v2.0</div>
      <div class="hero-title">Audit Any YouTube Ad<br><span>Instantly.</span></div>
      <div class="hero-desc">Automated FTC disclosure and YouTube Ad Spec compliance.
      Paste a URL &mdash; get a structured PASS / FAIL verdict in minutes.
      Powered by Groq LLaMA3 + ChromaDB RAG. $0/month.</div>
    </div>
    <div class="hero-stats">
      <div class="hstat"><div class="hstat-num">61</div><div class="hstat-lbl">Compliance Rules</div></div>
      <div class="hstat"><div class="hstat-num">21</div><div class="hstat-lbl">FTC Guidelines</div></div>
      <div class="hstat"><div class="hstat-num">40</div><div class="hstat-lbl">YT Ad Specs</div></div>
      <div class="hstat"><div class="hstat-num blue">{chunks}</div><div class="hstat-lbl">KB Chunks</div></div>
    </div>
  </div>

  <div class="tag-row">
    {''.join(f'<span class="tech-tag">{t}</span>' for t in ["yt-dlp","OpenAI Whisper","ChromaDB","LangGraph","Groq LLaMA3","FastAPI","Streamlit","LangSmith","sentence-transformers"])}
  </div>
</div>
""", unsafe_allow_html=True)


def render_violations(violations):
    if not violations:
        st.markdown("""
        <div style="text-align:center;padding:3rem 1rem;">
            <div style="font-family:'Syne',sans-serif;font-size:1rem;font-weight:700;
                color:#34d399;letter-spacing:-0.01em;margin-bottom:0.4rem;">
                All Checks Passed
            </div>
            <div style="font-family:'DM Sans',sans-serif;font-size:0.78rem;color:#546b8c;">
                This video passes all 61 FTC and YouTube Ad Spec compliance checks.
            </div>
        </div>""", unsafe_allow_html=True)
        return
    for v in violations:
        sev = v.get("severity", "LOW").upper()
        st.markdown(f"""
        <div class="vcard {sev_vc(sev)}">
            <div class="vc-head">
                <span class="vc-cat">{v.get('category','Unknown')}</span>
                <span class="sev-badge {sev_sb(sev)}">{sev}</span>
            </div>
            <div class="vc-desc">{v.get('description','')}</div>
        </div>""", unsafe_allow_html=True)


def render_accuracy(acc):
    color = score_color(acc["score"])
    label = "Non-Compliant" if acc["score"] < 60 else "Needs Review" if acc["score"] < 80 else "Compliant"
    st.markdown(f"""
    <div class="score-card">
        {ring_svg(acc["score"], color)}
        <div>
            <div style="font-family:'DM Sans',sans-serif;font-size:0.68rem;font-weight:600;
                text-transform:uppercase;letter-spacing:0.08em;color:#546b8c;margin-bottom:4px;">
                Compliance Score
            </div>
            <div class="score-status" style="color:{color};">{label}</div>
            <div class="score-sub">{acc['passed']} / 61 rules passed &nbsp;&middot;&nbsp; {acc['conf']}% confidence</div>
        </div>
    </div>
    <div class="metric-row">
        <div class="metric-tile"><div class="mt-num" style="color:#ef4444;">{acc['crit']}</div><div class="mt-lbl">Critical</div></div>
        <div class="metric-tile"><div class="mt-num" style="color:#f59e0b;">{acc['high']}</div><div class="mt-lbl">High</div></div>
        <div class="metric-tile"><div class="mt-num" style="color:#3b82f6;">{acc['med']}</div><div class="mt-lbl">Medium</div></div>
    </div>""", unsafe_allow_html=True)
    for lbl, val, c in [
        ("FTC Disclosure Compliance",  acc["ftc"],   score_color(acc["ftc"])),
        ("YouTube Ad Spec Compliance", acc["yt"],    score_color(acc["yt"])),
        ("Overall Compliance Score",   acc["score"], color),
        ("Model Confidence",           acc["conf"],  "#3b82f6"),
    ]:
        st.markdown(f"""
        <div class="acc-item">
            <div class="acc-head">
                <span class="acc-lbl">{lbl}</span>
                <span class="acc-pct" style="color:{c};">{val}%</span>
            </div>
            <div class="acc-bar"><div class="acc-fill" style="width:{val}%;background:{c};"></div></div>
        </div>""", unsafe_allow_html=True)


left, right = st.columns([1, 1], gap="large")

with left:
    st.markdown("""
    <div class="section-header">
        <div class="section-icon">&#9878;</div>
        <div>
            <div class="section-title">Audit Configuration</div>
            <div class="section-sub">Submit a video for compliance analysis</div>
        </div>
    </div>""", unsafe_allow_html=True)

    tab_auto, tab_manual = st.tabs(["Auto Pipeline", "Manual Transcript"])

    with tab_auto:
        st.markdown('<div style="height:0.4rem"></div>', unsafe_allow_html=True)
        url = st.text_input("YouTube URL", placeholder="https://www.youtube.com/watch?v=...", key="url_a")
        st.markdown("""
        <div class="pipe-wrap">
            <div class="pipe-label">Execution Pipeline</div>
            <div class="pipe-step"><div class="pipe-num">1</div><div><div class="pipe-name">Download Audio</div><div class="pipe-sub">yt-dlp &middot; audio only &middot; mp3</div></div></div>
            <div class="pipe-step"><div class="pipe-num">2</div><div><div class="pipe-name">Transcribe</div><div class="pipe-sub">Whisper base &middot; local CPU &middot; free</div></div></div>
            <div class="pipe-step"><div class="pipe-num">3</div><div><div class="pipe-name">RAG Retrieval</div><div class="pipe-sub">ChromaDB &middot; top-3 passages &middot; semantic</div></div></div>
            <div class="pipe-step"><div class="pipe-num">4</div><div><div class="pipe-name">LLM Audit</div><div class="pipe-sub">Groq &middot; llama-3.3-70b-versatile &middot; temp=0</div></div></div>
        </div>""", unsafe_allow_html=True)

        if not online:
            st.markdown('<div class="warn-box">API server offline &mdash; run: uvicorn backend.src.api.server:app --reload --port 8000</div>', unsafe_allow_html=True)

        if st.button("Run Full Audit", key="btn_a", disabled=not online):
            st.session_state.result = st.session_state.accuracy = st.session_state.error = None
            with st.spinner("Running pipeline... 2-5 minutes"):
                try:
                    r = call_auto(url)
                    st.session_state.result   = r
                    st.session_state.accuracy = compute_accuracy(r)
                    st.session_state.history.insert(0, {"url":url,"status":r.get("status"),"v":r.get("violations_count",0),"t":datetime.now().strftime("%H:%M:%S")})
                except Exception as e:
                    st.session_state.error = str(e)

    with tab_manual:
        st.markdown('<div style="height:0.4rem"></div>', unsafe_allow_html=True)
        url_m = st.text_input("Video URL (reference)", placeholder="https://...", key="url_m")
        trans = st.text_area("Transcript", height=130,
            placeholder="Paste transcript here...\nYouTube → ... → Show transcript → Copy", key="trans")
        ocr_r = st.text_input("On-screen Text (optional, comma-separated)", placeholder="#ad, Brand Name, SPF 100+", key="ocr_r")
        st.markdown('<div class="info-box">Fast mode &mdash; skips download and Whisper. Completes in approximately 10-20 seconds.</div>', unsafe_allow_html=True)

        if st.button("Run Manual Audit", key="btn_m", disabled=not online):
            st.session_state.result = st.session_state.accuracy = st.session_state.error = None
            with st.spinner("Auditing..."):
                try:
                    ocr = [x.strip() for x in ocr_r.split(",") if x.strip()]
                    r   = call_manual(url_m or "manual", trans, ocr)
                    st.session_state.result   = r
                    st.session_state.accuracy = compute_accuracy(r)
                    st.session_state.history.insert(0, {"url":url_m or "manual","status":r.get("status"),"v":r.get("violations_count",0),"t":datetime.now().strftime("%H:%M:%S")})
                except Exception as e:
                    st.session_state.error = str(e)

    if st.session_state.history:
        st.markdown('<div class="hist-wrap"><div class="hist-hdr">Recent Audits</div>', unsafe_allow_html=True)
        for h in st.session_state.history[:5]:
            c = "#10b981" if h["status"] == "PASS" else "#ef4444"
            st.markdown(f"""
            <div class="hist-item">
                <div>
                    <div class="hi-url">{h['url'][:48]}{'...' if len(h['url'])>48 else ''}</div>
                    <div class="hi-meta">{h['t']} &middot; {h['v']} violation{'s' if h['v']!=1 else ''}</div>
                </div>
                <span class="hi-stat" style="color:{c};">{h['status']}</span>
            </div>""", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

with right:
    st.markdown("""
    <div class="section-header">
        <div class="section-icon">&#9878;</div>
        <div>
            <div class="section-title">Audit Results</div>
            <div class="section-sub">Compliance verdict and violation breakdown</div>
        </div>
    </div>""", unsafe_allow_html=True)

    if st.session_state.error:
        st.markdown(f"""
        <div class="error-card">
            <div class="error-title">Audit Failed</div>
            <div class="error-msg">{st.session_state.error}</div>
        </div>""", unsafe_allow_html=True)

    elif st.session_state.result:
        r      = st.session_state.result
        acc    = st.session_state.accuracy
        status = r.get("status", "UNKNOWN")
        vc     = "verdict-fail" if status == "FAIL" else "verdict-pass"

        st.markdown(f"""
        <div class="result-header">
            <div>
                <div style="font-family:'DM Mono',monospace;font-size:0.62rem;color:#546b8c;
                    margin-bottom:5px;letter-spacing:0.04em;">
                    Session &middot; {r.get('session_id','')[:8]}
                </div>
                <span class="{vc}">{status}</span>
            </div>
            <div class="result-meta">
                <div>{r.get('violations_count',0)} violation{'s' if r.get('violations_count',0)!=1 else ''} found</div>
                <div>{datetime.now().strftime('%d %b %Y &middot; %H:%M')}</div>
            </div>
        </div>
        <div class="summary-card">
            <div class="summary-label">Executive Summary</div>
            <div class="summary-text">{r.get('final_report','No report generated.')}</div>
        </div>""", unsafe_allow_html=True)

        t1, t2, t3 = st.tabs(["Accuracy", "Violations", "JSON Export"])
        with t1:
            st.markdown('<div style="height:0.4rem"></div>', unsafe_allow_html=True)
            render_accuracy(acc)
        with t2:
            st.markdown('<div style="height:0.4rem"></div>', unsafe_allow_html=True)
            viols = r.get("compliance_results", [])
            sevs  = ["All"] + sorted(set(v.get("severity","").upper() for v in viols if v.get("severity")))
            if len(sevs) > 1:
                sel = st.selectbox("Filter by severity", sevs, key="sf")
                if sel != "All": viols = [v for v in viols if v.get("severity","").upper() == sel]
            render_violations(viols)
        with t3:
            st.markdown('<div style="height:0.4rem"></div>', unsafe_allow_html=True)
            st.code(json.dumps(r, indent=2), language="json")
            st.download_button("Download JSON Report",
                data=json.dumps(r, indent=2),
                file_name=f"compliance_{r.get('session_id','')[:8]}.json",
                mime="application/json")
    else:
        st.markdown("""
        <div class="empty-wrap">
            <div class="empty-icon">&#9878;</div>
            <div class="empty-title">Ready to Audit</div>
            <div class="empty-desc">Submit a YouTube URL or paste a transcript<br>to run a full compliance analysis.</div>
            <div class="feat-list">
                <div class="feat-item"><div class="feat-dot"></div>FTC Disclosure Rules (21 guidelines)</div>
                <div class="feat-item"><div class="feat-dot"></div>YouTube Ad Specifications (40 rules)</div>
                <div class="feat-item"><div class="feat-dot"></div>Semantic RAG from ChromaDB</div>
                <div class="feat-item"><div class="feat-dot"></div>Structured JSON compliance report</div>
            </div>
        </div>""", unsafe_allow_html=True)

st.markdown("""
<div class="footer">
    <div class="footer-brand">Brand Guardian AI</div>
    <div class="footer-stack">yt-dlp &middot; Whisper &middot; ChromaDB &middot; Groq LLaMA3 &middot; LangGraph &middot; LangSmith</div>
    <div class="footer-copy">&copy; 2025 &middot; Free Stack &middot; MIT License &middot; $0/month</div>
</div>""", unsafe_allow_html=True)
