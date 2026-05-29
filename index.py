import streamlit as st
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from shared_utils import init_session_state, inject_custom_styling, render_footer

st.set_page_config(
    page_title="Protovec | Advanced AI Industrial Scheduler",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_custom_styling()
init_session_state()

st.markdown(
    """
<style>
    /* Fixed Glassmorphism Navbar */
    div.navbar {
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
    }
    
    .logo-section {
        display: flex;
        align-items: center;
        gap: 0.8rem;
    }
    .logo-icon {
        font-size: 1.8rem;
        line-height: 1;
    }
    .logo-text {
        font-size: 1.4rem;
        font-weight: 800;
        color: #ffffff;
        letter-spacing: -0.5px;
        background: linear-gradient(135deg, #ffffff 0%, #94a3b8 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .nav-section {
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }
    
    /* Navigation Buttons - NO underlines, smooth scale transitions */
    div.navbar a.nav-btn, div.navbar a.nav-btn:hover, div.navbar a.nav-btn:focus, div.navbar a.nav-btn:active {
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
    }
    div.navbar a.nav-btn:hover {
        background: rgba(255, 255, 255, 0.08) !important;
        color: #ffffff !important;
        text-decoration: none !important;
        transform: translateY(-1px);
    }
    div.navbar a.nav-btn.active {
        background: linear-gradient(135deg, #3b82f6 0%, #1d4ed8 100%) !important;
        color: #ffffff !important;
        text-decoration: none !important;
        box-shadow: 0 4px 14px rgba(59, 130, 246, 0.35);
    }
    
    /* Hide Streamlit components and offset top padding */
    [data-testid="stHeader"] {
        display: none !important;
    }
    .block-container {
        padding-top: 6.5rem !important;
    }
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
</style>
""",
    unsafe_allow_html=True,
)

query_params = st.query_params
current_page = query_params.get("page", "configuration")

pages = {
    "configuration": {"label": "Configuration", "icon": "⚙️"},
    "execution": {"label": "Execution", "icon": "📊"},
    "analysis": {"label": "Analysis", "icon": "📈"},
    "saved_configs": {"label": "Saved Configs", "icon": "☁️"},
}

nav_links_html = "".join(
    f'<a href="?page={key}" class="nav-btn {"active" if current_page == key else ""}">{val["icon"]} {val["label"]}</a>'
    for key, val in pages.items()
)

st.markdown(
    f"""
<div class="navbar">
    <div class="logo-section">
        <span class="logo-icon">🏭</span>
        <span class="logo-text">TankFlowAi</span>
    </div>
    <div class="nav-section">
        {nav_links_html}
    </div>
</div>
""",
    unsafe_allow_html=True,
)

parent = Path(__file__).parent

if current_page == "configuration":
    exec(open(parent / "configuration.py", encoding="utf-8").read())
elif current_page == "execution":
    exec(open(parent / "execution.py", encoding="utf-8").read())
elif current_page == "analysis":
    exec(open(parent / "analysis.py", encoding="utf-8").read())
elif current_page == "saved_configs":
    exec(open(parent / "saved_configs.py", encoding="utf-8").read())
else:
    exec(open(parent / "configuration.py", encoding="utf-8").read())

render_footer()
