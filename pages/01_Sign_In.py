import streamlit as st
import sys
from datetime import datetime
from pathlib import Path

root = Path(__file__).parent.parent
sys.path.append(str(root))

from shared_utils import inject_custom_styling, check_session_timeout

inject_custom_styling()

import mongo_db

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "user" not in st.session_state:
    st.session_state.user = None
if "form_error" not in st.session_state:
    st.session_state.form_error = ""

if st.session_state.authenticated and st.session_state.user:
    check_session_timeout()
    u = st.session_state.user
    initials = "".join(w[0].upper() for w in u.get("name", "U").split()[:2])
    role = u.get("role", "")
    is_admin = role == "Admin"

    st.markdown(
        f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    html, body, [class*="css"] {{ font-family: 'Inter', sans-serif !important; }}
    .stApp {{ background: #0f172a !important; }}
    #MainMenu, footer, header {{ visibility: hidden; }}
    .block-container {{ padding: 4rem 1rem 2rem !important; max-width: 420px !important; margin: 0 auto !important; }}
    .brand-wrap {{ text-align: center; margin-bottom: 2.5rem; }}
    .brand-logo {{
        display: inline-flex; align-items: center; justify-content: center;
        width: 58px; height: 58px;
        background: linear-gradient(135deg, #1e40af, #3b82f6);
        border-radius: 15px; font-size: 27px; margin-bottom: 16px;
        box-shadow: 0 4px 20px rgba(59,130,246,0.35);
    }}
    .brand-wrap h1 {{ font-size: 1.6rem; font-weight: 700; color: #f1f5f9; margin: 0 0 6px; letter-spacing: -0.4px; }}
    .brand-wrap .brand-sub {{ font-size: 0.7rem; color: #475569; letter-spacing: 2px; text-transform: uppercase; margin: 0; }}
    .welcome-card {{
        background: #1e293b; border: 1px solid #2d3f57;
        border-radius: 16px; padding: 2.5rem 2rem; text-align: center;
    }}
    .welcome-avatar {{
        width: 64px; height: 64px; border-radius: 50%;
        background: linear-gradient(135deg, #1e40af, #3b82f6);
        display: flex; align-items: center; justify-content: center;
        font-size: 1.5rem; color: #fff; font-weight: 700; margin: 0 auto 1.25rem;
    }}
    .welcome-card h2 {{ font-size: 1.25rem; font-weight: 700; color: #f1f5f9; margin-bottom: 4px; }}
    .welcome-card p  {{ font-size: 0.84rem; color: #64748b; margin-bottom: 1.5rem; line-height: 1.6; }}
    .badge {{
        display: inline-block; background: #172554; color: #93c5fd;
        font-size: 0.72rem; font-weight: 600; padding: 4px 12px;
        border-radius: 20px; margin-bottom: 1rem; border: 1px solid #1e3a8a;
    }}
    div[data-testid="stButton"] > button[kind="primary"] {{
        background: linear-gradient(135deg, #1e40af, #3b82f6) !important;
        color: #fff !important; border: none !important;
        border-radius: 9px !important; font-size: 0.9rem !important;
        font-weight: 600 !important; padding: 12px 0 !important;
        width: 100% !important; box-shadow: 0 4px 14px rgba(59,130,246,0.3) !important;
    }}
    div[data-testid="stButton"] > button[kind="secondary"] {{
        background: transparent !important; border: 1.5px solid #334155 !important;
        color: #64748b !important; border-radius: 9px !important;
        font-size: 0.85rem !important; font-weight: 500 !important; width: 100% !important;
    }}
    div[data-testid="stButton"] > button[kind="secondary"]:hover {{
        border-color: #3b82f6 !important; color: #f1f5f9 !important;
    }}
    .page-footer {{ text-align:center; font-size:0.7rem; color:#2d3f57; margin-top:2rem; }}
    </style>
    <div class="brand-wrap">
      <div class="brand-logo">🏭</div>
      <h1>Protovec</h1>
      <p class="brand-sub">Advanced Industrial Scheduler · V16.0</p>
    </div>
    <div class="welcome-card">
      <div class="welcome-avatar">{initials}</div>
      <div class="badge">✓ Authenticated</div>
      <h2>Welcome, {u.get("name", "").split()[0]}!</h2>
      <p>Signed in to <strong style="color:#cbd5e1">Protovec</strong><br>
         Role: <strong style="color:#cbd5e1">{role}</strong></p>
    </div>
    """,
        unsafe_allow_html=True,
    )

    st.write("")
    if is_admin:
        c1, c2, c3 = st.columns(3)
        with c1:
            if st.button("🏗️  Workspace", type="primary", use_container_width=True):
                st.switch_page("pages/02_Workspace.py")
        with c2:
            if st.button("🔧  Admin Panel", type="primary", use_container_width=True):
                st.switch_page("pages/03_Admin_Panel.py")
        with c3:
            if st.button("Sign Out", type="secondary", use_container_width=True):
                st.session_state.authenticated = False
                st.session_state.user = None
                st.session_state.form_error = ""
                st.session_state.pop("login_time", None)
                st.session_state.pop("last_activity", None)
                st.rerun()
    else:
        c1, c2 = st.columns(2)
        with c1:
            if st.button("🏗️  Open Workspace", type="primary", use_container_width=True):
                st.switch_page("pages/02_Workspace.py")
        with c2:
            if st.button("Sign Out", type="secondary", use_container_width=True):
                st.session_state.authenticated = False
                st.session_state.user = None
                st.session_state.form_error = ""
                st.session_state.pop("login_time", None)
                st.session_state.pop("last_activity", None)
                st.rerun()
    st.stop()

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif !important; }
.stApp { background: #0f172a !important; }
#MainMenu, footer, header { visibility: hidden; }
.block-container {
    padding: 4rem 1rem 2rem !important;
    max-width: 420px !important;
    margin: 0 auto !important;
}
.brand-wrap { text-align: center; margin-bottom: 2.5rem; }
.brand-logo {
    display: inline-flex; align-items: center; justify-content: center;
    width: 58px; height: 58px;
    background: linear-gradient(135deg, #1e40af, #3b82f6);
    border-radius: 15px; font-size: 27px; margin-bottom: 16px;
    box-shadow: 0 4px 20px rgba(59,130,246,0.35);
}
.brand-wrap h1 {
    font-size: 1.6rem; font-weight: 700; color: #f1f5f9;
    margin: 0 0 6px; letter-spacing: -0.4px;
}
.brand-wrap .brand-sub {
    font-size: 0.7rem; color: #475569;
    letter-spacing: 2px; text-transform: uppercase; margin: 0;
}
.card-title { font-size: 1.25rem; font-weight: 700; color: #f1f5f9; margin: 0 0 4px; }
.card-sub   { font-size: 0.84rem; color: #64748b; margin: 0 0 1.25rem; }
div[data-testid="stForm"] {
    background: #1e293b !important;
    border: 1px solid #2d3f57 !important;
    border-radius: 16px !important;
    padding: 2.25rem 2rem 2rem !important;
}
div[data-testid="stTextInput"] label {
    font-size: 0.75rem !important;
    font-weight: 600 !important;
    color: #94a3b8 !important;
    letter-spacing: 0.6px !important;
    text-transform: uppercase !important;
    margin-bottom: 5px !important;
}
div[data-testid="stTextInput"] input {
    background: #0f172a !important;
    border: 1.5px solid #334155 !important;
    border-radius: 8px !important;
    color: #f1f5f9 !important;
    font-size: 0.92rem !important;
    padding: 11px 14px !important;
    caret-color: #3b82f6;
    transition: border-color 0.18s, box-shadow 0.18s !important;
}
div[data-testid="stTextInput"] input::placeholder { color: #3d5068 !important; }
div[data-testid="stTextInput"] input:focus {
    border-color: #3b82f6 !important;
    box-shadow: 0 0 0 3px rgba(59,130,246,0.12) !important;
    outline: none !important;
}
div[data-testid="stTextInput"] > div:focus-within {
    box-shadow: none !important; border-color: transparent !important;
}
.helper-row { display:flex; justify-content:flex-end; margin-bottom:1.1rem; }
.helper-row a { font-size:0.78rem; color:#3b82f6; text-decoration:none; font-weight:500; }
.helper-row a:hover { text-decoration:underline; }
div[data-testid="stFormSubmitButton"] > button {
    background: linear-gradient(135deg, #1e40af, #3b82f6) !important;
    color: #fff !important; border: none !important;
    border-radius: 9px !important;
    font-size: 0.93rem !important;
    font-weight: 600 !important;
    padding: 13px 0 !important;
    width: 100% !important;
    letter-spacing: 0.2px !important;
    box-shadow: 0 4px 18px rgba(59,130,246,0.32) !important;
    transition: opacity 0.2s, transform 0.15s !important;
}
div[data-testid="stFormSubmitButton"] > button:hover {
    opacity: 0.88 !important; transform: translateY(-1px) !important;
}
.err-box {
    background: #450a0a; border: 1px solid #7f1d1d;
    color: #fca5a5; border-radius: 8px;
    padding: 10px 14px; font-size: 0.83rem; margin-bottom: 1.25rem;
}
.page-footer { text-align:center; font-size:0.7rem; color:#2d3f57; margin-top:2rem; }
</style>
""",
    unsafe_allow_html=True,
)

st.markdown(
    """
<div class="brand-wrap">
  <div class="brand-logo">🏭</div>
  <h1>Protovec</h1>
  <p class="brand-sub">Advanced Industrial Scheduler · V16.0</p>
</div>
""",
    unsafe_allow_html=True,
)

with st.form("form_signin", clear_on_submit=False):
    st.markdown(
        '<p class="card-title">Welcome back</p>'
        '<p class="card-sub">Sign in to your plant configuration workspace</p>',
        unsafe_allow_html=True,
    )
    if st.session_state.form_error:
        st.markdown(
            f'<div class="err-box">⚠️ {st.session_state.form_error}</div>',
            unsafe_allow_html=True,
        )
    email = st.text_input("Work Email", placeholder="engineer@plant.com")
    password = st.text_input(
        "Password", placeholder="Enter your password", type="password"
    )
    st.markdown(
        '<div class="helper-row"><a href="#">Forgot password?</a></div>',
        unsafe_allow_html=True,
    )
    submit = st.form_submit_button("Sign In to Workspace", use_container_width=True)

if submit:
    if not email or not password:
        st.session_state.form_error = "Please enter your email and password."
        st.rerun()
    else:
        result = mongo_db.authenticate_user(email, password)
        if result["ok"]:
            st.session_state.authenticated = True
            st.session_state.user = result["user"]
            st.session_state.form_error = ""
            st.session_state.login_time = datetime.now()
            st.session_state.last_activity = datetime.now()
            st.rerun()
        else:
            st.session_state.form_error = result["error"]
            st.rerun()

st.markdown(
    '<div class="page-footer">Protovec v16.0 · Advanced Industrial Automation · © 2026</div>',
    unsafe_allow_html=True,
)
