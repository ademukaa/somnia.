"""Somnia - Sleep & Cognitive Performance Tracker (Streamlit)."""
import random
import time as _t
from datetime import date, datetime, time, timezone

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots
from scipy import stats

import db

st.set_page_config(page_title="Somnia", page_icon="🌙", layout="wide")
db.init_db()

PURPLE, LILAC, DARK = "#7c5cbf", "#c9b8ee", "#1e1533"
MIN_PAIRS = 5
MIN_RT, MAX_RT = 100, 2000     # ms; outside this range an attempt is invalid
MEM_LEN, MEM_ROUNDS, MEM_SHOW_S = 6, 3, 3.0

FACTS = [
    "Dolphins sleep with half of their brain at a time, so the other half can keep watch.",
    "Sea otters sometimes hold hands while they sleep so they don't drift apart.",
    "You spend roughly a third of your life asleep.",
    "Your brain replays and strengthens new memories while you sleep.",
    "Going about 17-19 hours without sleep can slow reactions about as much as being slightly drunk.",
    "Giraffes get by on just a few hours of sleep a day.",
    "Most vivid dreams happen during REM sleep, which comes in cycles of roughly 90 minutes.",
    "Cooler, darker bedrooms help most people fall asleep faster.",
]

# =====================================================================
# Styling
# =====================================================================
st.markdown(
    "<style>@import url('https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;700;800"
    "&family=Quicksand:wght@500;600;700&display=swap');</style>",
    unsafe_allow_html=True,
)
st.markdown(
    """
<style>
html { font-size:17px; }
.stApp, .stMarkdown, p, label, input, button, textarea, li { font-family:'Nunito',sans-serif !important; }
h1, h2, h3, .brand, .banner h2 { font-family:'Quicksand',sans-serif !important; letter-spacing:.2px; }
#MainMenu, footer { visibility:hidden; }
header[data-testid="stHeader"] { background:transparent; }
.stApp { background:linear-gradient(160deg,#241848 0%,#4a3590 50%,#9b7fe0 100%) !important;
    background-attachment:fixed !important; }
.block-container { padding-top:2rem; max-width:1300px; }

[data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] h3 { color:#ffffff; }
[data-testid="stMain"] [data-testid="stCaptionContainer"] { color:#e4d9ff; }
[data-testid="stMain"] label p { color:#f1ebff; font-weight:600; }

div[data-testid="stVerticalBlockBorderWrapper"] {
    background:white; border:none !important; border-radius:22px;
    box-shadow:0 10px 30px rgba(20,8,60,.35); padding:.4rem .6rem; }
[data-testid="stMain"] div[data-testid="stVerticalBlockBorderWrapper"] :is(p,h1,h2,h3) { color:#1e1533; }
[data-testid="stMain"] div[data-testid="stVerticalBlockBorderWrapper"] label p { color:#3b2a6b; }

section[data-testid="stSidebar"] { background:linear-gradient(180deg,#1a1233 0%,#2e2260 100%); border-right:none; }
section[data-testid="stSidebar"] * { color:#efe8ff !important; }
div[role="radiogroup"] label { padding:.65rem 1rem; border-radius:14px; width:100%; transition:.2s; font-size:1.05rem; }
div[role="radiogroup"] label:hover { background:rgba(255,255,255,.14); }
.brand { font-size:2rem; font-weight:700; margin:.2rem 0 .1rem 0; }
.greet { color:#cdbdf5 !important; margin-bottom:1rem; }
.sidecard { background:rgba(255,255,255,.09); border-radius:16px; padding:14px 16px; margin:10px 0; font-size:.92rem; }

div.stButton > button, div[data-testid="stFormSubmitButton"] > button {
    background:linear-gradient(90deg,#7c5cbf,#b08cf0); color:white; border:none;
    border-radius:14px; padding:.7rem 1.3rem; font-weight:700; font-size:1.02rem;
    box-shadow:0 4px 16px rgba(176,140,240,.45); transition:.2s; }
div.stButton > button:hover, div[data-testid="stFormSubmitButton"] > button:hover {
    transform:translateY(-2px); box-shadow:0 8px 22px rgba(176,140,240,.65); color:white; }
div[data-baseweb="input"], div[data-baseweb="select"] > div { border-radius:12px; }

.card { background:white; border-radius:20px; padding:20px 24px; height:100%;
    box-shadow:0 10px 26px rgba(20,8,60,.30); transition:.25s; }
.card:hover { transform:translateY(-4px); }
.card .lbl { color:#6b5f85; font-size:.9rem; font-weight:600; }
.card .val { font-size:2.2rem; font-weight:800; line-height:1.25;
    background:linear-gradient(90deg,#4b3a85,#a07ae8); -webkit-background-clip:text;
    -webkit-text-fill-color:transparent; }
.card .sub { color:#6b5f85; font-size:.85rem; }
.stars { color:#a07ae8; font-size:2rem; letter-spacing:4px; -webkit-text-fill-color:#a07ae8; }

.banner { background:linear-gradient(120deg,#12082e 0%,#5b3fb0 60%,#c3a6ff 100%);
    border-radius:26px; padding:26px 36px; margin-bottom:22px; min-height:150px;
    display:flex; align-items:center; justify-content:space-between; gap:20px;
    box-shadow:0 12px 40px rgba(176,140,240,.45); overflow:hidden; }
.banner h2 { color:white !important; margin:0 0 6px 0; font-size:2.2rem; }
.banner p { color:#e4d9ff; margin:0; font-size:1.05rem; }
.banner .art svg { height:130px; width:auto; animation:floaty 6s ease-in-out infinite; }

.ring { width:190px; height:190px; border-radius:50%; margin:14px auto; transition:.15s; }
.ring.go { background:#3ecf8e; box-shadow:0 0 40px #3ecf8e; }
.ring.wait { animation:pulse 1.4s ease-in-out infinite; }
.hint { text-align:center; font-weight:700; }
.seq { text-align:center; }
.seq span { display:inline-block; width:64px; height:64px; line-height:64px; margin:7px;
    border-radius:16px; background:linear-gradient(145deg,#a07ae8,#6a4fb3); color:white;
    font-size:1.9rem; font-weight:800; text-align:center; box-shadow:0 6px 14px rgba(80,50,140,.45); }

@keyframes floaty { 0%,100% { transform:translateY(0); } 50% { transform:translateY(-10px); } }
@keyframes twinkle { 0%,100% { opacity:1; } 50% { opacity:.2; } }
@keyframes pulse { 0%,100% { box-shadow:0 0 0 0 rgba(176,140,240,.6); } 50% { box-shadow:0 0 0 22px rgba(176,140,240,0); } }
.moonwrap { animation:floaty 6s ease-in-out infinite; text-align:center; }
.tw { animation:twinkle 2.5s ease-in-out infinite; }
</style>""",
    unsafe_allow_html=True,
)

LOGIN_CSS = """
<style>
.stApp { background:linear-gradient(135deg,#1e1533 0%,#43347a 55%,#8f78d1 100%) !important; }
.stApp h1, .stApp label p, .stApp [data-testid="stCaptionContainer"],
.stApp button[role="tab"] p { color:#f1ebff !important; }
div[data-testid="stVerticalBlockBorderWrapper"] { background:rgba(255,255,255,.12) !important;
    backdrop-filter:blur(8px); box-shadow:0 8px 32px rgba(0,0,0,.25) !important; }
div[data-testid="stForm"] { border:none !important; padding:0 !important; }
div[data-baseweb="input"] { background:white !important; }
.stApp h1 { font-size:2.6rem; }
</style>"""

MOON_SVG = """
<svg viewBox="0 0 420 420" xmlns="http://www.w3.org/2000/svg" style="width:100%;max-width:460px">
<defs>
<radialGradient id="glow" cx="50%" cy="50%" r="50%">
<stop offset="0%" stop-color="#b9a4f2" stop-opacity=".55"/><stop offset="100%" stop-color="#b9a4f2" stop-opacity="0"/></radialGradient>
<linearGradient id="moon" x1="0" y1="0" x2="1" y2="1">
<stop offset="0%" stop-color="#f4eeff"/><stop offset="100%" stop-color="#9d86e0"/></linearGradient>
<mask id="cut"><rect width="420" height="420" fill="white"/><circle cx="250" cy="170" r="105" fill="black"/></mask>
</defs>
<circle cx="210" cy="210" r="200" fill="url(#glow)"/>
<g stroke="#b9a4f2" stroke-width="1.6" opacity=".8" fill="none">
<path d="M70 300 L130 250 L120 190 L170 150"/><path d="M130 250 L190 290 L250 270"/>
<path d="M300 320 L330 260 L300 210"/><path d="M330 260 L380 230"/></g>
<g fill="#d9ccf5"><circle cx="70" cy="300" r="6"/><circle cx="130" cy="250" r="7"/><circle cx="120" cy="190" r="5"/>
<circle cx="170" cy="150" r="6"/><circle cx="190" cy="290" r="5"/><circle cx="250" cy="270" r="6"/>
<circle cx="300" cy="320" r="6"/><circle cx="330" cy="260" r="7"/><circle cx="300" cy="210" r="5"/><circle cx="380" cy="230" r="6"/></g>
<circle cx="190" cy="205" r="125" fill="url(#moon)" mask="url(#cut)"/>
<g fill="white" class="tw"><path d="M330 90 l5 13 13 5 -13 5 -5 13 -5 -13 -13 -5 13 -5z"/>
<path d="M90 110 l4 10 10 4 -10 4 -4 10 -4 -10 -10 -4 10 -4z"/>
<path d="M360 160 l3 8 8 3 -8 3 -3 8 -3 -8 -8 -3 8 -3z"/><circle cx="60" cy="200" r="3"/><circle cx="270" cy="60" r="3"/><circle cx="220" cy="370" r="3"/></g>
</svg>"""

ART_MOON = """<svg viewBox="0 0 300 150" xmlns="http://www.w3.org/2000/svg">
<defs><radialGradient id="bg2" cx="50%" cy="50%" r="50%"><stop offset="0%" stop-color="#ffffff" stop-opacity=".5"/>
<stop offset="100%" stop-color="#ffffff" stop-opacity="0"/></radialGradient>
<mask id="bc"><rect width="300" height="150" fill="white"/><circle cx="182" cy="48" r="34" fill="black"/></mask></defs>
<circle cx="165" cy="62" r="64" fill="url(#bg2)"/>
<circle cx="160" cy="62" r="42" fill="#f6f0ff" mask="url(#bc)"/>
<g fill="white" class="tw"><circle cx="40" cy="30" r="2.5"/><circle cx="250" cy="25" r="2.5"/><circle cx="270" cy="70" r="2"/>
<path d="M230 45 l3 8 8 3 -8 3 -3 8 -3 -8 -8 -3 8 -3z"/><path d="M70 55 l2 6 6 2 -6 2 -2 6 -2 -6 -6 -2 6 -2z"/></g>
<g fill="#ffffff" opacity=".93"><ellipse cx="80" cy="120" rx="62" ry="20"/><ellipse cx="135" cy="106" rx="40" ry="22"/>
<ellipse cx="215" cy="124" rx="72" ry="18"/><ellipse cx="256" cy="108" rx="34" ry="18"/></g></svg>"""

ART_BRAIN = """<svg viewBox="0 0 300 150" xmlns="http://www.w3.org/2000/svg">
<g stroke="#e4d9ff" stroke-width="2" fill="none" opacity=".85">
<path d="M30 110 L80 70 L130 95 L175 45 L225 80 L270 40"/><path d="M80 70 L100 20 L175 45"/><path d="M130 95 L160 135 L225 80"/></g>
<g fill="#ffffff"><circle cx="30" cy="110" r="7"/><circle cx="80" cy="70" r="9"/><circle cx="130" cy="95" r="7"/>
<circle cx="175" cy="45" r="10"/><circle cx="225" cy="80" r="8"/><circle cx="270" cy="40" r="7"/>
<circle cx="100" cy="20" r="6"/><circle cx="160" cy="135" r="6"/></g>
<g fill="#c3a6ff" class="tw"><circle cx="175" cy="45" r="16" opacity=".35"/><circle cx="80" cy="70" r="14" opacity=".35"/></g></svg>"""

ART_CHART = """<svg viewBox="0 0 300 150" xmlns="http://www.w3.org/2000/svg">
<defs><linearGradient id="ac" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#ffffff" stop-opacity=".6"/>
<stop offset="100%" stop-color="#ffffff" stop-opacity="0"/></linearGradient></defs>
<path d="M10 120 C50 110 70 50 110 70 S170 130 200 70 S260 20 290 40 L290 140 L10 140z" fill="url(#ac)"/>
<path d="M10 120 C50 110 70 50 110 70 S170 130 200 70 S260 20 290 40" stroke="#fff" stroke-width="4" fill="none"/>
<g fill="#fff" class="tw"><circle cx="110" cy="70" r="6"/><circle cx="200" cy="70" r="6"/><circle cx="290" cy="40" r="6"/></g></svg>"""


def banner(title, sub, art):
    st.markdown(f'<div class="banner"><div><h2>{title}</h2><p>{sub}</p></div>'
                f'<div class="art">{art}</div></div>', unsafe_allow_html=True)


def card(label, value, sub=""):
    sub_html = f'<div class="sub">{sub}</div>' if sub else ""
    st.markdown(f'<div class="card"><div class="lbl">{label}</div>'
                f'<div class="val">{value}</div>{sub_html}</div>', unsafe_allow_html=True)


# =====================================================================
# Small helpers (greeting, moon phase, easter eggs)
# =====================================================================
def greeting():
    h = datetime.now().hour
    if h < 5:
        return "Still up? 🦉"
    if h < 12:
        return "Good morning ☀️"
    if h < 18:
        return "Good afternoon 🌤️"
    if h < 23:
        return "Good evening 🌆"
    return "Time to wind down 🌙"


def moon_phase():
    ref = datetime(2000, 1, 6, 18, 14, tzinfo=timezone.utc)   # a known new moon
    cycle = 29.530588853
    age = ((datetime.now(timezone.utc) - ref).total_seconds() / 86400) % cycle
    phases = [("🌑", "New moon"), ("🌒", "Waxing crescent"), ("🌓", "First quarter"),
              ("🌔", "Waxing gibbous"), ("🌕", "Full moon"), ("🌖", "Waning gibbous"),
              ("🌗", "Last quarter"), ("🌘", "Waning crescent")]
    return phases[int(age / cycle * 8 + 0.5) % 8]


def sleep_easter_eggs(dur, bed, quality):
    if dur == 8:
        st.balloons()
        st.toast("The perfect 8 hours. Legendary.", icon="🏆")
    elif 7 <= dur <= 9:
        st.snow()
        st.toast("Sweet dreams were had.", icon="😴")
    elif dur < 4:
        st.toast("Under 4 hours - your brain would like a word.", icon="🦉")
    elif dur > 10:
        st.toast("Hibernation mode activated.", icon="🐻")
    if 2 <= bed.hour < 5:
        st.toast("Welcome to the 3 AM club.", icon="🦇")
    if quality == 5 and dur >= 9:
        st.toast("Sleeping Beauty approves.", icon="👑")


# =====================================================================
# Login / registration
# =====================================================================
def login_page():
    st.markdown(LOGIN_CSS, unsafe_allow_html=True)
    left, right = st.columns([1.05, 1], vertical_alignment="center")
    with left:
        with st.container(border=True):
            st.markdown("# Welcome to Somnia")
            st.caption("Understand your sleep. Explore your mind.")
            tab_in, tab_up = st.tabs(["Sign in", "Create an account"])
            with tab_in:
                with st.form("login"):
                    email = st.text_input("Email")
                    pw = st.text_input("Password", type="password")
                    if st.form_submit_button("Sign in", width="stretch"):
                        uid = db.authenticate(email, pw)
                        if uid:
                            st.session_state.uid = uid
                            st.session_state.email = email.strip().lower()
                            st.rerun()
                        else:
                            st.error("Incorrect email or password.")
            with tab_up:
                with st.form("register"):
                    email = st.text_input("Email", key="r_email")
                    pw = st.text_input("Password (min. 8 characters)", type="password", key="r_pw")
                    pw2 = st.text_input("Confirm password", type="password", key="r_pw2")
                    if st.form_submit_button("Create account", width="stretch"):
                        if pw != pw2:
                            st.error("Passwords do not match.")
                        else:
                            ok, msg = db.register(email, pw)
                            (st.success if ok else st.error)(msg)
            st.caption("Somnia is an educational self-monitoring tool, not a clinical diagnostic instrument.")
    with right:
        st.markdown('<div class="moonwrap">' + MOON_SVG + "</div>", unsafe_allow_html=True)


# =====================================================================
# Sleep tracking
# =====================================================================
def sleep_page(uid):
    banner("Your Sleep Journal", "Log last night and see how it shapes your mind.", ART_MOON)
    box = st.container(border=True)
    c1, c2 = box.columns(2)
    with c1:
        d = st.date_input("Date you woke up", value=date.today(), max_value=date.today())
        bed = st.time_input("Bedtime", value=time(23, 0), step=300)
    with c2:
        wake = st.time_input("Wake-up time", value=time(7, 0), step=300)
        quality = st.select_slider("Perceived sleep quality (1 = poor, 5 = excellent)",
                                   options=[1, 2, 3, 4, 5], value=3)
    dur = db.sleep_duration(bed, wake)
    h, m = int(dur), round((dur % 1) * 60)
    st.write("")
    if st.button("Save sleep record", width="stretch"):
        try:
            saved = db.add_sleep(uid, d, bed, wake, quality)
            st.success("Sleep record saved.")
            sleep_easter_eggs(saved, bed, quality)
        except ValueError as e:
            st.error(str(e))

    df = db.sleep_df(uid)
    k1, k2, k3 = st.columns(3)
    with k1:
        card("Total sleep duration", f"{h} h {m:02d} min", "for the times above")
    with k2:
        card("Sleep quality", f'<span class="stars">{"★" * quality}{"☆" * (5 - quality)}</span>')
    with k3:
        if df.empty:
            card("Latest summary", "-", "no records yet")
        else:
            last = df.iloc[-1]
            card("Latest summary", f"{last.duration_hours:g} h",
                 f"{last.sleep_date} - {'★' * int(last.quality)}{'☆' * (5 - int(last.quality))}")
    st.write("")
    st.subheader("Your records")
    if df.empty:
        st.info("No sleep records yet. Save one above, or load sample data from the sidebar.")
    else:
        df = df.rename(columns={"sleep_date": "Date", "bedtime": "Bedtime",
                                "wake_time": "Wake-up", "duration_hours": "Hours",
                                "quality": "Quality", "created_at": "Saved at"})
        st.dataframe(df.iloc[::-1], width="stretch", hide_index=True)


# =====================================================================
# Cognitive tests
# =====================================================================
RING_IDLE = '<div class="ring" style="border:16px solid #1e1533;background:white"></div>'
RING_WAIT = ('<div class="ring wait" style="border:16px solid #c9b8ee;background:white"></div>'
             '<p class="hint">counting sheep... 🐑 wait for green</p>')
RING_GO = '<div class="ring go"></div><p class="hint">NOW!</p>'


def reaction_test(uid):
    s = st.session_state
    s.setdefault("rt_times", [])
    s.setdefault("rt_stage", "idle")
    n = len(s.rt_times)
    st.markdown("### Reaction Time")
    st.caption("Wait for the ring to turn green, then press **React!** as fast as you can. "
               "Timing includes a small app delay, so compare results over time "
               "rather than against other tools.")

    if n >= 10:
        mean = db.add_reaction(uid, s.rt_times)
        st.success(f"Test complete. Mean reaction time: **{mean:.0f} ms** (saved).")
        if mean < 250:
            st.balloons()
            st.toast("Lightning reflexes!", icon="⚡")
        elif mean > 450:
            st.toast("Coffee time?", icon="☕")
        s.rt_times, s.rt_stage = [], "idle"
        return

    st.write(f"Attempt {n + 1} of 10")
    ring = st.empty()

    if s.rt_stage == "idle":
        ring.markdown(RING_IDLE, unsafe_allow_html=True)
        if st.button("Start test" if n == 0 else "Next attempt", key="rt_start", width="stretch"):
            ring.markdown(RING_WAIT, unsafe_allow_html=True)
            _t.sleep(random.uniform(1.5, 4.0))
            ring.markdown(RING_GO, unsafe_allow_html=True)
            s.rt_stim = _t.perf_counter()
            s.rt_stage = "ready"
            st.button("React!", key="rt_react", width="stretch")   # shown in this same run
        if s.rt_times:
            st.caption("Previous: " + ", ".join(f"{t:.0f} ms" for t in s.rt_times))
    elif s.rt_stage == "ready":
        ring.markdown(RING_GO, unsafe_allow_html=True)
        if st.button("React!", key="rt_react", width="stretch"):
            rt = (_t.perf_counter() - s.rt_stim) * 1000
            s.rt_stage = "idle"
            if MIN_RT <= rt <= MAX_RT:
                s.rt_times.append(rt)
                s.last_rt_msg = f"{rt:.0f} ms"
            else:
                s.last_rt_msg = f"Invalid attempt ({rt:.0f} ms) - please retry."
            st.rerun()
    if s.get("last_rt_msg") and s.rt_stage == "idle":
        st.info(s.pop("last_rt_msg"))
    if s.rt_times and st.button("Reset test", key="rt_reset"):
        s.rt_times, s.rt_stage = [], "idle"
        st.rerun()


def memory_test(uid):
    s = st.session_state
    s.setdefault("mem_stage", "idle")
    s.setdefault("mem_scores", [])
    st.markdown("### Sequence Recall")
    st.caption(f"Memorise the {MEM_LEN}-digit sequence ({MEM_SHOW_S:.0f} s), then type it from memory. "
               f"{MEM_ROUNDS} rounds.")

    if s.mem_stage == "idle":
        st.markdown('<div class="seq">' + "".join(f"<span>{c}</span>" for c in "135789")
                    + "</div>", unsafe_allow_html=True)
        if st.button("Begin assessment", key="mem_begin", width="stretch"):
            s.mem_scores, s.mem_stage = [], "show"
            st.rerun()
    elif s.mem_stage == "show":
        s.mem_seq = "".join(random.choice("123456789") for _ in range(MEM_LEN))
        st.write(f"Round {len(s.mem_scores) + 1} of {MEM_ROUNDS}")
        box = st.empty()
        box.markdown('<div class="seq">' + "".join(f"<span>{c}</span>" for c in s.mem_seq)
                     + "</div>", unsafe_allow_html=True)
        _t.sleep(MEM_SHOW_S)
        box.empty()
        s.mem_stage = "recall"
        st.rerun()
    elif s.mem_stage == "recall":
        st.write(f"Round {len(s.mem_scores) + 1} of {MEM_ROUNDS} - enter the sequence")
        with st.form("mem_form", clear_on_submit=True):
            ans = st.text_input(f"{MEM_LEN} digits", max_chars=MEM_LEN)
            if st.form_submit_button("Submit", width="stretch"):
                ans = ans.strip()
                if not (ans.isdigit() and len(ans) == MEM_LEN):
                    st.error(f"Please enter exactly {MEM_LEN} digits.")
                else:
                    hits = sum(a == b for a, b in zip(ans, s.mem_seq))
                    s.mem_scores.append(hits / MEM_LEN * 100)
                    s.mem_stage = "done" if len(s.mem_scores) >= MEM_ROUNDS else "show"
                    st.rerun()
    elif s.mem_stage == "done":
        acc = float(np.mean(s.mem_scores))
        db.add_memory(uid, acc, len(s.mem_scores))
        st.success(f"Accuracy: **{acc:.1f}%** (saved).")
        if acc == 100:
            st.balloons()
            st.toast("Elephant memory!", icon="🐘")
        s.mem_stage = "idle"


def tests_page(uid):
    banner("Cognitive Assessments", "Quick tests of reaction speed and working memory.", ART_BRAIN)
    a, b = st.columns(2)
    with a:
        with st.container(border=True):
            reaction_test(uid)
    with b:
        with st.container(border=True):
            memory_test(uid)


# =====================================================================
# Insights dashboard
# =====================================================================
def pearson(x, y):
    """Algorithm 4: Pearson r on complete pairs, or None if insufficient."""
    p = pd.DataFrame({"x": x, "y": y}).dropna()
    if len(p) < MIN_PAIRS or p.x.std() == 0 or p.y.std() == 0:
        return None, len(p)
    r, pv = stats.pearsonr(p.x, p.y)
    return (r, pv), len(p)


def strength(r):
    a = abs(r)
    word = ("very weak" if a < 0.2 else "weak" if a < 0.4 else "moderate" if a < 0.6
            else "strong" if a < 0.8 else "very strong")
    return f"{word} {'negative' if r < 0 else 'positive'}"


def style(fig, title, height=380):
    fig.update_layout(title=dict(text=title, font=dict(family="Quicksand", size=18, color=DARK)),
                      height=height, margin=dict(t=55, b=20, l=10, r=10),
                      paper_bgcolor="white", plot_bgcolor="white",
                      font=dict(family="Nunito", color="#3b2a6b"),
                      legend=dict(orientation="h", y=-0.22))
    fig.update_xaxes(gridcolor="#f0eafb")
    return fig


def dual_chart(df, ycol, ylabel, title, color):
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_scatter(x=df.sleep_date, y=df.duration_hours, name="Sleep (h)", mode="lines+markers",
                    line=dict(color=PURPLE, width=3, shape="spline"),
                    fill="tozeroy", fillcolor="rgba(124,92,191,0.18)")
    d = df.dropna(subset=[ycol])
    if d.empty:
        fig.add_annotation(text="No test results on the same days as sleep records yet.<br>"
                                "Take a test on a day you logged sleep.",
                           xref="paper", yref="paper", x=.5, y=.5, showarrow=False,
                           font=dict(size=14, color="#6b5f85"))
    else:
        fig.add_scatter(x=d.sleep_date, y=d[ycol], name=ylabel, mode="lines+markers",
                        line=dict(color=color, width=3, shape="spline"), secondary_y=True)
    fig.update_yaxes(title_text="Sleep (hours)", secondary_y=False, gridcolor="#eee8fa")
    fig.update_yaxes(title_text=ylabel, secondary_y=True, showgrid=False)
    return style(fig, title)


def scatter_chart(df, ycol, ylabel, title):
    d = df.dropna(subset=[ycol])
    fig = go.Figure(go.Scatter(x=d.duration_hours, y=d[ycol], mode="markers",
                               marker=dict(size=12, color=PURPLE), name="Days"))
    if len(d) >= 2 and d.duration_hours.std() > 0:
        k, c = np.polyfit(d.duration_hours, d[ycol], 1)
        xs = np.array([d.duration_hours.min(), d.duration_hours.max()])
        fig.add_scatter(x=xs, y=k * xs + c, mode="lines", name="Trend",
                        line=dict(color=DARK, dash="dash"))
    fig.update_xaxes(title_text="Sleep duration (hours)")
    fig.update_yaxes(title_text=ylabel, gridcolor="#eee8fa")
    return style(fig, title)


def trend_chart(r, m):
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    if not r.empty:
        fig.add_scatter(x=r.created_at, y=r.mean_ms, name="Reaction (ms)", mode="lines+markers",
                        line=dict(color="#e0568a", width=3, shape="spline"),
                        fill="tozeroy", fillcolor="rgba(224,86,138,0.10)")
    if not m.empty:
        fig.add_scatter(x=m.created_at, y=m.accuracy_pct, name="Memory (%)", mode="lines+markers",
                        line=dict(color="#3a86d6", width=3, shape="spline"), secondary_y=True)
    fig.update_yaxes(title_text="Reaction (ms)", secondary_y=False, gridcolor="#eee8fa")
    fig.update_yaxes(title_text="Memory (%)", secondary_y=True, showgrid=False)
    return style(fig, "Performance trend across sessions")


def insights_page(uid):
    banner("Your Cognitive Insights", "How your sleep and performance move together.", ART_CHART)
    s, r, m = db.sleep_df(uid), db.reaction_df(uid), db.memory_df(uid)
    if s.empty and r.empty and m.empty:
        with st.container(border=True):
            st.markdown("### No data yet")
            st.write("Log some sleep and take the tests - or fill the charts with clearly "
                     "synthetic sample data to see how the dashboard works.")
            if st.button("Load sample data (14 days)", key="demo_main"):
                db.add_sample_data(uid)
                st.rerun()
        return

    lo = min(s.sleep_date) if not s.empty else date.today().isoformat()
    hi = max(s.sleep_date) if not s.empty else date.today().isoformat()
    rng = st.date_input("Date range", value=(date.fromisoformat(lo), date.fromisoformat(hi)))
    if isinstance(rng, (tuple, list)) and len(rng) == 2:
        a, b = rng[0].isoformat(), rng[1].isoformat()
        s = s[(s.sleep_date >= a) & (s.sleep_date <= b)]
        r = r[(r.created_at.str[:10] >= a) & (r.created_at.str[:10] <= b)]
        m = m[(m.created_at.str[:10] >= a) & (m.created_at.str[:10] <= b)]
    df = db.paired_df(uid)
    if not df.empty and isinstance(rng, (tuple, list)) and len(rng) == 2:
        df = df[(df.sleep_date >= a) & (df.sleep_date <= b)]

    c1, c2, c3 = st.columns(3)
    with c1:
        card("Average sleep duration", f"{s.duration_hours.mean():.2f} h" if not s.empty else "-")
    with c2:
        card("Mean reaction time", f"{r.mean_ms.mean():.0f} ms" if not r.empty else "-")
    with c3:
        card("Working-memory accuracy", f"{m.accuracy_pct.mean():.1f} %" if not m.empty else "-")
    st.write("")

    if not df.empty:
        g1, g2 = st.columns(2)
        with g1:
            with st.container(border=True):
                st.plotly_chart(dual_chart(df, "mean_ms", "Reaction time (ms)",
                                           "Sleep duration vs reaction time", "#e0568a"),
                                width="stretch")
        with g2:
            with st.container(border=True):
                st.plotly_chart(dual_chart(df, "accuracy_pct", "Memory accuracy (%)",
                                           "Sleep duration vs working-memory accuracy", "#3a86d6"),
                                width="stretch")

    t1, t2 = st.columns([1.7, 1])
    with t1:
        if not r.empty or not m.empty:
            with st.container(border=True):
                st.plotly_chart(trend_chart(r, m), width="stretch")
    with t2:
        st.markdown("#### Pearson correlation")
        for label, ycol, hint in (("Reaction time", "mean_ms", "negative = more sleep, faster reactions"),
                                  ("Memory accuracy", "accuracy_pct", "positive = more sleep, better recall")):
            if df.empty:
                card(label, "Insufficient data")
            else:
                res, n = pearson(df.duration_hours, df[ycol])
                if res is None:
                    card(label, "Not enough data", f"Need {MIN_PAIRS}+ paired days ({n} so far)")
                else:
                    card(f"{label} vs sleep (n = {n}, p = {res[1]:.3f})", f"r = {res[0]:+.2f}",
                         f"{strength(res[0])} - {hint}")
            st.write("")

    if not df.empty:
        with st.expander("Scatter plots: each dot is one day"):
            e1, e2 = st.columns(2)
            e1.plotly_chart(scatter_chart(df, "mean_ms", "Reaction time (ms)",
                                          "Reaction time by sleep duration"), width="stretch")
            e2.plotly_chart(scatter_chart(df, "accuracy_pct", "Memory accuracy (%)",
                                          "Memory accuracy by sleep duration"), width="stretch")
    st.caption("Pairs are matched by date (wake-up date = test date). Correlation does not "
               "imply causation; this is an educational tool, not a diagnostic instrument.")


# =====================================================================
# Router
# =====================================================================
NAV = {"🌙  Sleep Tracking": sleep_page, "🧠  Cognitive Tests": tests_page,
       "📊  Insights": insights_page}


def sidebar(uid):
    s = st.session_state
    s.setdefault("fact", random.randrange(len(FACTS)))
    icon, name = moon_phase()
    with st.sidebar:
        st.markdown('<div class="brand">🌙 Somnia</div>'
                    f'<div class="greet">{greeting()}</div>', unsafe_allow_html=True)
        page = st.radio("Navigate", list(NAV), label_visibility="collapsed")
        st.markdown(f'<div class="sidecard">{icon} <b>Tonight\'s moon</b><br>{name}</div>'
                    f'<div class="sidecard">💡 <b>Sleep fact</b><br>{FACTS[s.fact]}</div>',
                    unsafe_allow_html=True)
        if st.button("Another fact", key="fact_btn", width="stretch"):
            s.fact = (s.fact + 1) % len(FACTS)
            st.rerun()
        with st.expander("Data tools"):
            st.caption("Sample data is synthetic - it only demonstrates the charts.")
            if st.button("Load sample data", key="demo_side", width="stretch"):
                db.add_sample_data(uid)
                st.rerun()
            sure = st.checkbox("I want to delete all my records")
            if st.button("Delete my records", key="wipe", disabled=not sure, width="stretch"):
                db.delete_all_data(uid)
                st.rerun()
        st.divider()
        st.caption(s.email)
        if st.button("Sign out", width="stretch"):
            st.session_state.clear()
            st.rerun()
    return page


def main():
    if "uid" not in st.session_state:
        login_page()
        return
    uid = st.session_state.uid
    NAV[sidebar(uid)](uid)


main()
