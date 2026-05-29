import streamlit as st
import sys
import re
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from shared_utils import inject_custom_styling, render_footer, MONGO_AVAILABLE, mongo_db
import pandas as pd

st.set_page_config(
    page_title="TankFlowAi | Admin Panel",
    page_icon="🔧",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_custom_styling()

st.markdown(
    """
<style>
    div.navbar {
        position: fixed; top: 0; left: 0; right: 0;
        background: rgba(15, 23, 42, 0.92) !important;
        backdrop-filter: blur(14px) !important;
        -webkit-backdrop-filter: blur(14px) !important;
        padding: 0.7rem 2rem;
        display: flex; align-items: center;
        justify-content: space-between;
        z-index: 999999;
        border-bottom: 1px solid rgba(255,255,255,0.06);
        box-shadow: 0 4px 30px rgba(0,0,0,0.25);
    }
    .logo-section { display: flex; align-items: center; gap: 0.8rem; }
    .logo-icon { font-size: 1.6rem; line-height: 1; }
    .logo-text {
        font-size: 1.3rem; font-weight: 800; color: #ffffff;
        letter-spacing: -0.5px;
        background: linear-gradient(135deg, #ffffff 0%, #94a3b8 100%);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }
    .back-link {
        color: #94a3b8 !important; text-decoration: none !important;
        font-weight: 600; font-size: 0.88rem;
        padding: 0.45rem 1rem; border-radius: 8px;
        transition: all 0.2s ease;
        border: 1px solid rgba(255,255,255,0.06);
    }
    .back-link:hover {
        background: rgba(255,255,255,0.08) !important;
        color: #ffffff !important; border-color: rgba(255,255,255,0.15);
    }

    .user-row {
        background: rgba(30, 41, 59, 0.5);
        border: 1px solid rgba(255,255,255,0.04);
        border-radius: 10px;
        padding: 0.6rem 1rem;
        margin-bottom: 0.4rem;
        transition: all 0.15s ease;
    }
    .user-row:hover {
        background: rgba(30, 41, 59, 0.8);
        border-color: rgba(59, 130, 246, 0.2);
    }
    .badge-active {
        display: inline-block; padding: 0.15rem 0.6rem;
        border-radius: 20px; font-size: 0.75rem; font-weight: 600;
        background: rgba(34, 197, 94, 0.15); color: #4ade80;
    }
    .badge-inactive {
        display: inline-block; padding: 0.15rem 0.6rem;
        border-radius: 20px; font-size: 0.75rem; font-weight: 600;
        background: rgba(239, 68, 68, 0.15); color: #f87171;
    }

    .user-row {
        background: rgba(30, 41, 59, 0.5);
        border: 1px solid rgba(255,255,255,0.04);
        border-radius: 10px;
        padding: 0.55rem 0.8rem;
        margin-bottom: 0.35rem;
        transition: all 0.15s ease;
    }
    .user-row:hover {
        background: rgba(30, 41, 59, 0.8);
        border-color: rgba(59, 130, 246, 0.2);
    }
    .badge-active {
        display: inline-block; padding: 0.15rem 0.6rem;
        border-radius: 20px; font-size: 0.75rem; font-weight: 600;
        background: rgba(34, 197, 94, 0.15); color: #4ade80;
    }
    .badge-inactive {
        display: inline-block; padding: 0.15rem 0.6rem;
        border-radius: 20px; font-size: 0.75rem; font-weight: 600;
        background: rgba(239, 68, 68, 0.15); color: #f87171;
    }

    [data-testid="stHeader"] { display: none !important; }
    .block-container { padding-top: 6rem !important; }
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
</style>
<div class="navbar">
    <div class="logo-section">
        <span class="logo-icon">🔧</span>
        <span class="logo-text">TankFlowAi Admin</span>
    </div>
    <div>
        <a href="/" class="back-link" target="_self">⬅ Back to App</a>
    </div>
</div>
""",
    unsafe_allow_html=True,
)

if not MONGO_AVAILABLE:
    st.error("❌ mongo_db.py module not found. Cannot connect to MongoDB.")
    st.stop()

# ─── helpers ─────────────────────────────────────────────────────────────────


def is_valid_email(email: str) -> bool:
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email.strip()))


def is_phone_valid(phone: str) -> bool:
    cleaned = re.sub(r"[\s\-\(\)\+]", "", phone)
    return len(cleaned) >= 7 and cleaned.isdigit()


def email_exists(email: str, exclude: str = "") -> bool:
    result = mongo_db.list_users()
    if not result["ok"]:
        return False
    for u in result["users"]:
        if (
            u["email"].lower() == email.strip().lower()
            and u["email"].lower() != exclude.lower()
        ):
            return True
    return False


# ─── tabs ────────────────────────────────────────────────────────────────────

tab_configs, tab_users = st.tabs(["☁️ Saved Configs", "👥 User Management"])

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 1: Saved Configs
# ═══════════════════════════════════════════════════════════════════════════════
with tab_configs:
    list_result = mongo_db.list_configs()
    if not list_result["ok"]:
        st.markdown(
            '<div class="step-banner"><h3>⚠️ MongoDB Connection</h3></div>',
            unsafe_allow_html=True,
        )
        st.error(list_result["error"])
        st.info(
            "💻 **Quick Setup:**\n\n"
            "1. [Download MongoDB Community Edition](https://www.mongodb.com/try/download/community)\n"
            "2. Install (runs as Windows service automatically)\n"
            "3. Restart this app"
        )
    else:
        configs = list_result["configs"]
        st.markdown(
            '<div class="step-banner"><h3>☁️ Saved Configurations</h3></div>',
            unsafe_allow_html=True,
        )
        col_list, col_actions = st.columns([2, 1])
        with col_list:
            st.markdown(f"**{len(configs)}** configuration(s) in database")
            if not configs:
                st.info("Generate sequence plans in the main app to save them here.")
            else:
                cfg_table = [
                    {
                        "Config Name": c["config_name"],
                        "Saved At (UTC)": c.get("saved_at", "")[:19].replace("T", " "),
                    }
                    for c in configs
                ]
                st.dataframe(cfg_table, use_container_width=True, hide_index=True)
        with col_actions:
            config_names = [c["config_name"] for c in configs]
            selected_cfg = st.selectbox(
                "Configuration",
                options=config_names if config_names else ["(none)"],
                disabled=not bool(config_names),
                label_visibility="collapsed",
            )
            if st.button(
                "📥 Load Config",
                use_container_width=True,
                disabled=not bool(config_names),
                type="primary",
            ):
                load_result = mongo_db.load_config(selected_cfg)
                if load_result["ok"]:
                    st.session_state.tanks_df = load_result["tanks_df"]
                    st.session_state.wagon_df = load_result["wagon_df"]
                    st.session_state.crosstrolly_df = load_result["crosstrolly_df"]
                    if (
                        load_result["sequence_df"] is not None
                        and not load_result["sequence_df"].empty
                    ):
                        st.session_state.results = load_result["sequence_df"]
                    st.session_state["config_name"] = selected_cfg
                    st.success(
                        f"✅ **{selected_cfg}** loaded! Go to main app to inspect."
                    )
                else:
                    st.error(load_result["error"])
            if st.button(
                "🗑️ Delete Config",
                use_container_width=True,
                disabled=not bool(config_names),
            ):
                del_result = mongo_db.delete_config(selected_cfg)
                if del_result["ok"]:
                    st.success(f"🗑️ **{selected_cfg}** deleted.")
                    st.rerun()
                else:
                    st.error(del_result["error"])
        st.divider()
        if config_names:
            st.markdown(
                f'<div class="step-banner"><h3>🔍 Preview: {selected_cfg}</h3></div>',
                unsafe_allow_html=True,
            )
            prev_result = mongo_db.load_config(selected_cfg)
            if prev_result["ok"]:
                ptab1, ptab2, ptab3, ptab4, ptab5 = st.tabs(
                    [
                        "📍 Station Master",
                        "🚂 Wagon Master",
                        "🔀 Crosstrolley",
                        "📋 Sequence",
                        "🧪 Dip Time",
                    ]
                )
                with ptab1:
                    st.dataframe(
                        prev_result["tanks_df"],
                        use_container_width=True,
                        hide_index=True,
                    )
                with ptab2:
                    st.dataframe(
                        prev_result["wagon_df"],
                        use_container_width=True,
                        hide_index=True,
                    )
                with ptab3:
                    st.dataframe(
                        prev_result["crosstrolly_df"],
                        use_container_width=True,
                        hide_index=True,
                    )
                with ptab4:
                    if prev_result["sequence_df"] is not None:
                        st.dataframe(
                            prev_result["sequence_df"],
                            use_container_width=True,
                            hide_index=True,
                        )
                    else:
                        st.info("No sequence saved.")
                with ptab5:
                    if prev_result["dip_df"] is not None:
                        st.dataframe(
                            prev_result["dip_df"],
                            use_container_width=True,
                            hide_index=True,
                        )
                    else:
                        st.info("No dip time log saved.")
            else:
                st.error(prev_result["error"])

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 2: User Management (Create / Edit / List)
# ═══════════════════════════════════════════════════════════════════════════════
with tab_users:
    users_result = mongo_db.list_users()
    all_users = users_result["users"] if users_result["ok"] else []

    # ─── Unified Create / Edit Form ──────────────────────────────────────────
    edit_data = st.session_state.get("edit_user_data")
    is_editing = edit_data is not None

    st.markdown(
        f'<div class="step-banner"><h3>{"✏️ Edit User" if is_editing else "👤 Create New User"}</h3></div>',
        unsafe_allow_html=True,
    )

    with st.form("user_form", clear_on_submit=not is_editing):
        c1, c2 = st.columns(2)
        with c1:
            f_name = st.text_input(
                "Full Name *",
                value=edit_data["name"] if is_editing else "",
                placeholder="John Doe",
            )
            f_email = st.text_input(
                "Email *",
                value=edit_data["email"] if is_editing else "",
                placeholder="john@example.com",
                disabled=is_editing,
            )
            f_number = st.text_input(
                "Phone Number",
                value=edit_data["number"] if is_editing else "",
                placeholder="+1234567890",
            )
        with c2:
            f_role = st.selectbox(
                "Role",
                options=["Operator", "Admin", "Viewer", "Engineer"],
                index=(
                    ["Operator", "Admin", "Viewer", "Engineer"].index(edit_data["role"])
                    if is_editing
                    and edit_data["role"] in ["Operator", "Admin", "Viewer", "Engineer"]
                    else 0
                ),
            )
            f_password = st.text_input(
                "Password *"
                if not is_editing
                else "New Password (blank = keep current)",
                type="password",
                placeholder="Min 6 characters"
                if not is_editing
                else "Leave blank to keep",
            )
            f_active = st.toggle(
                "Active", value=edit_data["isActive"] if is_editing else True
            )

        btn_label = "UPDATE USER" if is_editing else "CREATE USER"
        submitted = st.form_submit_button(
            btn_label, type="primary", use_container_width=True
        )

    if submitted:
        errors = []
        if not f_name.strip():
            errors.append("Name is required.")
        if not f_email.strip():
            errors.append("Email is required.")
        elif not is_valid_email(f_email):
            errors.append("Invalid email format.")
        if not is_editing:
            if email_exists(f_email):
                errors.append(f"Email '{f_email.strip()}' is already in use.")
            if not f_password.strip() or len(f_password.strip()) < 6:
                errors.append("Password must be at least 6 characters.")
        if f_number.strip() and not is_phone_valid(f_number):
            errors.append("Invalid phone number format.")
        if errors:
            for e in errors:
                st.error(e)
        else:
            target_email = edit_data["email"] if is_editing else f_email.strip()
            result = mongo_db.save_user(
                name=f_name.strip(),
                email=target_email,
                number=f_number.strip(),
                role=f_role,
                password=f_password if f_password else None,
                isActive=f_active,
            )
            if result["ok"]:
                st.success(
                    f"✅ User '{f_name.strip()}' {'updated' if is_editing else 'created'}!"
                )
                st.session_state.pop("edit_user_data", None)
                st.rerun()
            else:
                st.error(result["error"])

    if is_editing:
        if st.button("⬅️ Cancel Editing", use_container_width=True):
            st.session_state.pop("edit_user_data", None)
            st.rerun()

    # ─── Search + User List ──────────────────────────────────────────────────
    st.markdown("---")
    st.markdown(
        '<div class="step-banner"><h3>📋 Registered Users</h3></div>',
        unsafe_allow_html=True,
    )

    if "user_search" not in st.session_state:
        st.session_state.user_search = ""

    search_query = st.text_input(
        "", placeholder="🔍 Search by name or email...", key="user_search"
    ).lower()

    if not users_result["ok"]:
        st.error(users_result["error"])
    elif not all_users:
        st.info("No users created yet.")
    else:
        filtered = [
            u
            for u in all_users
            if search_query in u.get("name", "").lower()
            or search_query in u.get("email", "").lower()
        ]

        st.markdown(
            f'<div style="color:#94a3b8;font-size:0.8rem;margin-bottom:0.5rem;">'
            f"Showing {len(filtered)} of {len(all_users)} user(s)</div>",
            unsafe_allow_html=True,
        )

        for u in filtered:
            u_email = u.get("email", "")
            u_name = u.get("name", "")
            u_number = u.get("number", "")
            u_role = u.get("role", "")
            u_active = u.get("isActive", True)

            cols = st.columns([2.5, 1.5, 1, 1, 1, 1])
            with cols[0]:
                st.markdown(
                    f"**{u_name}**<br><span style='color:#94a3b8;font-size:0.8rem;'>{u_email}</span>",
                    unsafe_allow_html=True,
                )
            with cols[1]:
                st.markdown(
                    f"<span style='color:#94a3b8;'>{u_number}</span>",
                    unsafe_allow_html=True,
                )
            with cols[2]:
                st.markdown(
                    f"<span style='color:#60a5fa;font-weight:600;'>{u_role}</span>",
                    unsafe_allow_html=True,
                )
            with cols[3]:
                badge_cls = "badge-active" if u_active else "badge-inactive"
                label = "Active" if u_active else "Inactive"
                st.markdown(
                    f"<span class='{badge_cls}'>{label}</span>", unsafe_allow_html=True
                )
            with cols[4]:
                if st.button("Edit", key=f"edit_{u_email}", use_container_width=True):
                    st.session_state.edit_user_data = {
                        "name": u_name,
                        "email": u_email,
                        "number": u_number,
                        "role": u_role,
                        "isActive": u_active,
                    }
                    st.rerun()
            with cols[5]:
                if st.button("Delete", key=f"del_{u_email}", use_container_width=True):
                    del_res = mongo_db.delete_user(u_email)
                    if del_res["ok"]:
                        st.success(f"User '{u_name}' deactivated.")
                        st.rerun()
                    else:
                        st.error(del_res["error"])

        st.caption(f"Total: {len(all_users)} user(s)")

render_footer()
