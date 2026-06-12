import streamlit as st
import sys
from pathlib import Path

root = Path(__file__).parent.parent
sys.path.append(str(root))

from shared_utils import (
    init_session_state,
    inject_custom_styling,
    render_footer,
    check_session_timeout,
)

inject_custom_styling()

if not st.session_state.get("authenticated") or not st.session_state.get("user"):
    st.switch_page("pages/01_Sign_In.py")

check_session_timeout()

init_session_state()

user = st.session_state.user
role = user.get("role", "")
name = user.get("name", user.get("email", "User"))

admin_link_html = ""
if role == "Admin":
    admin_link_html = (
        '<a href="/Admin_Panel" class="nav-btn admin-link">🔧 Admin Panel</a>'
    )

st.markdown(
    f"""
<style>
    /* Fixed Glassmorphism Navbar */
    div.navbar {{
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        background: rgba(15, 23, 42, 0.85) !important;
        backdrop-filter: blur(12px) !important;
        -webkit-backdrop-filter: blur(12px) !important;
        padding: 0.75rem 2rem;
        display: flex;
        align-items: center;
        justify-content: space-between;
        z-index: 999999;
        border-bottom: 1px solid rgba(255, 255, 255, 0.08);
        box-shadow: 0 4px 30px rgba(0, 0, 0, 0.2);
    }}

    .logo-section {{
        display: flex;
        align-items: center;
        gap: 0.8rem;
    }}
    .logo-icon {{
        font-size: 1.8rem;
        line-height: 1;
    }}
    .logo-text {{
        font-size: 1.4rem;
        font-weight: 800;
        color: #ffffff;
        letter-spacing: -0.5px;
        background: linear-gradient(135deg, #ffffff 0%, #94a3b8 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }}

    .nav-section {{
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }}

    /* Navbar buttons */
    div.navbar a.nav-btn, div.navbar a.nav-btn:hover, div.navbar a.nav-btn:focus, div.navbar a.nav-btn:active,
    div.navbar span.nav-btn {{
        color: rgba(241, 245, 249, 0.8) !important;
        text-decoration: none !important;
        font-weight: 600;
        font-size: 0.92rem;
        padding: 0.5rem 1.1rem;
        border-radius: 8px;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
        border: none;
        background: transparent;
        cursor: pointer;
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
    }}
    div.navbar a.nav-btn:hover {{
        background: rgba(255, 255, 255, 0.08) !important;
        color: #ffffff !important;
        text-decoration: none !important;
        transform: translateY(-1px);
    }}
    div.navbar a.nav-btn.signout {{
        color: #fca5a5 !important;
    }}
    div.navbar a.nav-btn.signout:hover {{
        background: rgba(239, 68, 68, 0.15) !important;
        color: #fca5a5 !important;
    }}
    div.navbar a.nav-btn.admin-link {{
        color: #93c5fd !important;
    }}
    div.navbar a.nav-btn.admin-link:hover {{
        background: rgba(59, 130, 246, 0.15) !important;
        color: #93c5fd !important;
    }}
    div.navbar span.nav-btn {{
        cursor: default !important;
    }}
    div.navbar span.nav-btn .role-tag {{
        display: inline-block;
        background: rgba(59, 130, 246, 0.15);
        color: #93c5fd;
        font-size: 0.7rem;
        font-weight: 600;
        padding: 2px 10px;
        border-radius: 20px;
        border: 1px solid rgba(59, 130, 246, 0.25);
        margin-left: 4px;
    }}

    /* Hide Streamlit components and offset top padding */
    [data-testid="stHeader"] {{
        display: none !important;
    }}
    .block-container {{
        padding-top: 6.5rem !important;
    }}
    #MainMenu {{visibility: hidden;}}
    footer {{visibility: hidden;}}
    header {{visibility: hidden;}}

    /* Tabs — glassmorphism */
    div[data-testid="stTabs"] div[data-baseweb="tab-list"] {{
        background: rgba(15, 23, 42, 0.6) !important;
        backdrop-filter: blur(8px) !important;
        -webkit-backdrop-filter: blur(8px) !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 12px !important;
        padding: 4px !important;
        gap: 4px !important;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15) !important;
    }}
    div[data-testid="stTabs"] div[data-baseweb="tab"] {{
        height: 42px !important;
        background: transparent !important;
        border: none !important;
        color: #94a3b8 !important;
        font-weight: 600 !important;
        font-size: 0.9rem !important;
        border-radius: 8px !important;
        padding: 0 1.5rem !important;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
    }}
    div[data-testid="stTabs"] div[data-baseweb="tab"]:hover {{
        background: rgba(255, 255, 255, 0.06) !important;
        color: #ffffff !important;
    }}
    div[data-testid="stTabs"] div[data-baseweb="tab"][aria-selected="true"] {{
        background: linear-gradient(135deg, #3b82f6 0%, #1d4ed8 100%) !important;
        color: #ffffff !important;
        box-shadow: 0 4px 14px rgba(59, 130, 246, 0.35) !important;
    }}
</style>
<div class="navbar">
    <div class="logo-section">
        <span class="logo-icon">🏭</span>
        <span class="logo-text">TankFlowAi</span>
    </div>
    <div class="nav-section">
        <span class="nav-btn">
            👋 {name}
            <span class="role-tag">{role}</span>
        </span>
        {admin_link_html}
        <a href="/" class="nav-btn signout">🚪 Sign Out</a>
    </div>
</div>
""",
    unsafe_allow_html=True,
)

# ─── Tabs ────────────────────────────────────────────────────────────────────
parent = root
tab1, tab2, tab3 = st.tabs(["⚙️ Configuration", "📊 Execution", "📈 Analysis"])
with tab1:
    exec(open(parent / "configuration.py", encoding="utf-8").read())
with tab2:
    exec(open(parent / "execution.py", encoding="utf-8").read())
with tab3:
    exec(open(parent / "analysis.py", encoding="utf-8").read())

render_footer()
