import streamlit as st
import pandas as pd

from shared_utils import MONGO_AVAILABLE, mongo_db

if not MONGO_AVAILABLE:
    st.error("❌ mongo_db.py module not found. Cannot connect to MongoDB.")
else:
    list_result = mongo_db.list_configs()
    if not list_result["ok"]:
        st.markdown('<div class="step-banner"><h3>⚠️ MongoDB Database Connection</h3></div>', unsafe_allow_html=True)
        st.error(list_result["error"])
        st.info(
            "💻 **Quick Setup Instructions for TankFlowAi DB:**\n\n"
            "1. **Download MongoDB Community Edition** → [MongoDB Download Link](https://www.mongodb.com/try/download/community)\n"
            "2. **Install with default options** (runs automatically in the background as a Windows service)\n"
            "3. **Restart this application** — the database and collections will self-provision immediately."
        )
    else:
        configs = list_result["configs"]

        st.markdown('<div class="step-banner"><h3>☁️ Cloud Database Configurations</h3></div>', unsafe_allow_html=True)

        col_list, col_actions = st.columns([2, 1])

        with col_list:
            st.markdown(f"**{len(configs)} active configuration(s) stored in local database:**")
            if not configs:
                st.info("ℹ️ No saved configurations found. Generate sequence plans to save them to the DB.")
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
                "Select a configuration",
                options=config_names if config_names else ["(none)"],
                disabled=not bool(config_names),
            )

            st.write("")

            if st.button(
                "📥 LOAD CONFIG",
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
                        f"✅ Loaded **'{selected_cfg}'** successfully! Redirecting to Configuration to inspect..."
                    )
                    st.rerun()
                else:
                    st.error(load_result["error"])

            if st.button(
                "🗑️ DELETE CONFIG",
                use_container_width=True,
                disabled=not bool(config_names),
            ):
                del_result = mongo_db.delete_config(selected_cfg)
                if del_result["ok"]:
                    st.success(f"🗑️ Deleted **'{selected_cfg}'** from database.")
                    st.rerun()
                else:
                    st.error(del_result["error"])

        st.divider()

        if config_names:
            st.markdown(f'<div class="step-banner"><h3>🔍 Data Preview: {selected_cfg}</h3></div>', unsafe_allow_html=True)
            prev_result = mongo_db.load_config(selected_cfg)
            if prev_result["ok"]:
                ptab1, ptab2, ptab3, ptab4, ptab5 = st.tabs(
                    [
                        "📍 Station Master",
                        "🚂 Wagon Master",
                        "🔀 Crosstrolley Master",
                        "📋 Sequence Master",
                        "🧪 Dip Time Master",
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
                        st.info("No sequence saved for this config.")
                with ptab5:
                    if prev_result["dip_df"] is not None:
                        st.dataframe(
                            prev_result["dip_df"],
                            use_container_width=True,
                            hide_index=True,
                        )
                    else:
                        st.info("No dip time log saved for this config.")
            else:
                st.error(prev_result["error"])
