import streamlit as st
import sys
from pathlib import Path

root = Path(__file__).parent.parent
sys.path.append(str(root))

from shared_utils import init_session_state, inject_custom_styling, render_footer

inject_custom_styling()

if not st.session_state.get("authenticated") or not st.session_state.get("user"):
    st.switch_page("pages/01_Sign_In.py")

init_session_state()

user = st.session_state.user
role = user.get("role", "")
name = user.get("name", user.get("email", "User"))
first_name = name.split()[0] if name else "User"

nav_links_html = "".join(
    f'<a href="?page={key}" class="nav-btn {"active" if False else ""}">{val["icon"]} {val["label"]}</a>'
    for key, val in {
        "configuration": {"label": "Configuration", "icon": "⚙️"},
        "execution": {"label": "Execution", "icon": "📊"},
        "analysis": {"label": "Analysis", "icon": "📈"},
    }.items()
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

    .user-section {{
        display: flex;
        align-items: center;
        gap: 0.5rem;
        color: #94a3b8;
        font-size: 0.9rem;
    }}
    .user-section .role-tag {{
        display: inline-block;
        background: rgba(59, 130, 246, 0.15);
        color: #93c5fd;
        font-size: 0.7rem;
        font-weight: 600;
        padding: 2px 10px;
        border-radius: 20px;
        border: 1px solid rgba(59, 130, 246, 0.25);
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

    /* User action buttons */
    div.user-actions {{
        margin: 0.25rem 0 0.75rem;
        display: flex;
        justify-content: flex-end;
        gap: 0.5rem;
    }}
</style>
<div class="navbar">
    <div class="logo-section">
        <span class="logo-icon">🏭</span>
        <span class="logo-text">TankFlowAi</span>
    </div>
    <div class="user-section">
        👋 Hello, <strong style="color:#f1f5f9">{name}</strong>
        <span class="role-tag">{role}</span>
    </div>
</div>
""",
    unsafe_allow_html=True,
)

# ─── User actions (below navbar) ─────────────────────────────────────────────
with st.container():
    cols = st.columns([4, 1, 1])
    with cols[1]:
        if role == "Admin":
            if st.button("🔧 Admin Panel", use_container_width=True):
                st.switch_page("pages/03_Admin_Panel.py")
    with cols[2]:
        if st.button("🚪 Sign Out", use_container_width=True):
            st.session_state.authenticated = False
            st.session_state.user = None
            st.switch_page("pages/01_Sign_In.py")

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
