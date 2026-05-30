import streamlit as st

st.set_page_config(
    page_title="Protovec | Advanced AI Industrial Scheduler",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="collapsed",
)

if "users_seeded" not in st.session_state:
    try:
        from mongo_db import seed_default_users

        seed_default_users()
    except Exception:
        pass
    st.session_state.users_seeded = True

signin = st.Page("pages/01_Sign_In.py", title="Sign In", icon="🏭")
workspace = st.Page("pages/02_Workspace.py", title="Workspace", icon="🏗️")
admin = st.Page("pages/03_Admin_Panel.py", title="Admin Panel", icon="🔧")

pg = st.navigation([signin, workspace, admin], position="hidden")
pg.run()
