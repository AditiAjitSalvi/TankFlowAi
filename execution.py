import streamlit as st
import pandas as pd
from datetime import datetime

from shared_utils import init_session_state

init_session_state()

if st.session_state.results is None:
    st.info(
        "No sequence generated yet. Please configure and run the engine in the 'Configuration' page."
    )
else:
    st.markdown(
        '<div class="step-banner"><h3>📋 Instruction Sequence</h3></div>',
        unsafe_allow_html=True,
    )

    show_steady_exec = st.checkbox(
        " Analyze Steady-State Loads Only (Hide Warmups & Empty Moves)",
        value=False,
        help="Filters out IDs 900+ (Warmups) and 100+ (Post-Warmups) and empty moves.",
    )

    res_df = st.session_state.results.copy()

    if show_steady_exec:

        def is_steady_val(lid):
            try:
                val = int(float(str(lid).replace("L", "")))
                return 0 < val < 100
            except:
                return False

        res_df = res_df[res_df["LoadID"].apply(is_steady_val)].copy()
        res_df = res_df[
            res_df["Command"]
            .str.strip()
            .str.upper()
            .isin(["GET FROM", "PUT ON", "WAIT FOR SEC"])
        ].copy()

    rename_map = {
        "Wagon": "Wagon Number",
        "Command": "Instruction",
        "Value": "Station No",
        "Step No": "Instruction Sr No",
        "LoadID": "LOAD_NO",
        "FlightBar": "FlightBar",
        "AccumulatedTime": "ACCUMULATED TIME",
    }

    cols_to_use = [c for c in rename_map.keys() if c in res_df.columns]
    display_df = res_df[cols_to_use].rename(columns=rename_map)

    st.dataframe(display_df, use_container_width=True, height=500, hide_index=True)

    st.markdown(
        '<div class="step-banner"><h3>⚠️ Collision Warning & Reference Plan</h3></div>',
        unsafe_allow_html=True,
    )

    def highlight_collision(row):
        if "CollisionFlag" in row.index:
            if row["CollisionFlag"] == "COLLISION":
                return [
                    "background-color: #4a1d1d; color: #fca5a5; font-weight: bold;"
                ] * len(row)
            elif row["CollisionFlag"] == "PROXIMITY":
                return [
                    "background-color: #452a0a; color: #fde047; font-weight: bold;"
                ] * len(row)
        return [""] * len(row)

    res_df = st.session_state.results
    st.dataframe(
        res_df.style.apply(highlight_collision, axis=1),
        use_container_width=True,
        height=500,
    )

    csv = res_df.to_csv(index=False).encode("utf-8")

    st.write("")
    st.download_button(
        label="📥 Download Sequence (CSV)",
        data=csv,
        file_name=f"sequence_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
        mime="text/csv",
        use_container_width=True,
        type="primary",
    )
