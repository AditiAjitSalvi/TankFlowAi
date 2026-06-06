import streamlit as st
import pandas as pd
import sys
from pathlib import Path

from shared_utils import (
    init_session_state,
    inject_custom_styling,
    render_footer,
    VAdvanced16,
    MONGO_AVAILABLE,
    mongo_db,
    datafiles_path,
    standardize_wagon_df,
    standardize_tanks_df,
    standardize_ct_df,
)

init_session_state()

step1_container = st.container()

for _k in ["wagon_ver", "tanks_ver", "ct_ver"]:
    if _k not in st.session_state:
        st.session_state[_k] = 0

# ── Step 2: Wagon Settings ────────────────────────────────────────────────────
st.markdown(
    '<div class="step-banner"><h3>🚂 Step 2: Wagon Settings</h3></div>',
    unsafe_allow_html=True,
)

wagon_file = st.file_uploader(
    "Upload Wagon CSV",
    type=["csv"],
    key="up_wagon",
    label_visibility="collapsed",
)
if wagon_file:
    if st.session_state.get("last_wagon_file") != wagon_file.name:
        st.session_state.last_wagon_file = wagon_file.name
        df = pd.read_csv(wagon_file)
        clean_df = standardize_wagon_df(df)
        st.session_state.wagon_df = clean_df
        st.session_state.wagon_ver += 1

edited_wagon_df = st.data_editor(
    st.session_state.wagon_df,
    num_rows="dynamic",
    use_container_width=True,
    height=200,
    key=f"wagon_editor_v{st.session_state.wagon_ver}",
    column_config={
        "Plant_ID": st.column_config.NumberColumn(step=1),
        "Row_Number": st.column_config.NumberColumn(step=1),
        "Wagon_No": st.column_config.NumberColumn(step=1),
        "Minimum_Station_No": st.column_config.NumberColumn(step=1),
        "Maximum_Station_No": st.column_config.NumberColumn(step=1),
        "Basic_Position": st.column_config.NumberColumn(step=1),
    },
)

if st.button("💾 SAVE WAGON CONFIG", use_container_width=True):
    st.session_state.wagon_df = edited_wagon_df
    edited_wagon_df.to_csv(datafiles_path / "wagon_config.csv", index=False)
    st.success("Wagons Saved!")

# ── Step 3: Station Data ──────────────────────────────────────────────────────
st.markdown(
    '<div class="step-banner"><h3>📍 Step 3: Station Data</h3></div>',
    unsafe_allow_html=True,
)

st.file_uploader(
    "Upload Station CSV",
    type=["csv"],
    key="up_tanks",
    label_visibility="collapsed",
)
tanks_file = st.session_state.get("up_tanks")
if tanks_file:
    if st.session_state.get("last_tanks_file") != tanks_file.name:
        st.session_state.last_tanks_file = tanks_file.name
        df = pd.read_csv(tanks_file)
        clean_df = standardize_tanks_df(df)
        st.session_state.tanks_df = clean_df
        st.session_state.tanks_ver += 1

edited_tanks_df = st.data_editor(
    st.session_state.tanks_df,
    num_rows="dynamic",
    use_container_width=True,
    height=250,
    key=f"tanks_editor_v{st.session_state.tanks_ver}",
    column_config={
        "station_no": st.column_config.NumberColumn(step=1),
        "dip_time_sec": st.column_config.NumberColumn(label="Target Dip (s)", step=1),
        "min_dip_time_sec": st.column_config.NumberColumn(label="Min Dip (s)", step=1),
        "max_dip_time_sec": st.column_config.NumberColumn(label="Max Dip (s)", step=1),
        "Row": st.column_config.NumberColumn(step=1),
    },
)

if st.button("💾 SAVE STATION DATA", use_container_width=True):
    st.session_state.tanks_df = edited_tanks_df
    edited_tanks_df.to_csv(datafiles_path / "tanks_csv.csv", index=False)
    st.success("Stations Saved!")

# ── Step 4: Crosstrolley Data ─────────────────────────────────────────────────
st.markdown(
    '<div class="step-banner"><h3>🔀 Step 4: Crosstrolley Data</h3></div>',
    unsafe_allow_html=True,
)

st.file_uploader(
    "Upload Crosstrolley CSV",
    type=["csv"],
    key="up_ct",
    label_visibility="collapsed",
)
ct_file = st.session_state.get("up_ct")
if ct_file:
    if st.session_state.get("last_ct_file") != ct_file.name:
        st.session_state.last_ct_file = ct_file.name
        df = pd.read_csv(ct_file)
        clean_df = standardize_ct_df(df)
        st.session_state.crosstrolly_df = clean_df
        st.session_state.ct_ver += 1

edited_ct_df = st.data_editor(
    st.session_state.crosstrolly_df,
    num_rows="dynamic",
    use_container_width=True,
    height=200,
    key=f"crosstrolly_editor_v{st.session_state.ct_ver}",
    column_config={
        "ID": st.column_config.NumberColumn(step=1),
        "Plant_ID": st.column_config.NumberColumn(step=1),
        "CrossTrolleyNo": st.column_config.NumberColumn(step=1),
        "Row1StationNo": st.column_config.NumberColumn(step=1),
        "Row2StationNo": st.column_config.NumberColumn(step=1),
        "Speed": st.column_config.NumberColumn(format="%.1f"),
    },
)

if st.button("💾 SAVE CROSSTROLLEY DATA", use_container_width=True):
    st.session_state.crosstrolly_df = edited_ct_df
    edited_ct_df.to_csv(datafiles_path / "CrosstrollyMaster.csv", index=False)
    st.success("Crosstrolleys Saved!")

# ── Step 5: Parallel Groups Expander ──────────────────────────────────────────
st.write("")
with st.expander("📊 Step 5: Analyze Parallel Station Groups (Load Balancing)"):
    summary_data = []
    if not edited_tanks_df.empty:
        temp_tanks = edited_tanks_df.to_dict("records")
        if temp_tanks:
            curr_group = [temp_tanks[0]]
            for i in range(1, len(temp_tanks)):
                if temp_tanks[i].get("process_name") == curr_group[-1].get(
                    "process_name"
                ) and temp_tanks[i].get("process_name"):
                    curr_group.append(temp_tanks[i])
                else:
                    summary_data.append(
                        {
                            "Process": curr_group[0].get("process_name") or "(unnamed)",
                            "Stations": ", ".join(
                                [str(t.get("station_no")) for t in curr_group]
                            ),
                            "Count": len(curr_group),
                            "Logic": "Load Balancing"
                            if len(curr_group) > 1
                            else "Single Tank",
                        }
                    )
                    curr_group = [temp_tanks[i]]
            summary_data.append(
                {
                    "Process": curr_group[0].get("process_name") or "(unnamed)",
                    "Stations": ", ".join(
                        [str(t.get("station_no")) for t in curr_group]
                    ),
                    "Count": len(curr_group),
                    "Logic": "Load Balancing" if len(curr_group) > 1 else "Single Tank",
                }
            )
        st.table(pd.DataFrame(summary_data))
        st.caption(
            "When multiple stations have the same process name consecutively, "
            "the engine distributes loads across them to increase throughput."
        )

# ── Populate Step 1 at the Top of the Page ────────────────────────────────────
with step1_container:
    st.markdown(
        '<div class="step-banner"><h3>🚀 Step 1: Run Engine</h3></div>',
        unsafe_allow_html=True,
    )

    cfg_name_input = st.text_input(
        "Configuration Name (unique key for saving to DB)",
        value=st.session_state.get("config_name", ""),
        placeholder="e.g. Plant_A_Line1 or ZincFabric_Setup3",
        help="This name is the unique key that links all 5 tables in TankFlowAi DB.",
        key="config_name_input",
    )
    st.session_state["config_name"] = cfg_name_input.strip()

    c_run1, c_run2, c_run3 = st.columns([1, 1, 1])
    with c_run1:
        total_loads = st.number_input(
            "Number of Real Loads",
            min_value=1,
            value=10,
            step=1,
            help="The number of production loads to simulate (excludes warmup/post-warmup).",
        )
    with c_run2:
        n_flightbars = st.number_input(
            "Number of FlightBars",
            min_value=1,
            value=3,
            step=1,
            help="Physical carriers available in the system.",
        )
    with c_run3:
        st.write("")
        st.write("")
        run_button = st.button(
            "▶ START PHYSICS CALCULATION", type="primary", use_container_width=True
        )

    if run_button:
        if not st.session_state["config_name"]:
            st.error("⚠️ Please enter a Configuration Name before generating.")
        else:
            if MONGO_AVAILABLE:
                existing = mongo_db.list_configs()
                if existing["ok"]:
                    config_names = [c["config_name"] for c in existing["configs"]]
                    if st.session_state["config_name"] in config_names:
                        st.error(
                            f"⚠️ Configuration name **'{st.session_state['config_name']}'** already exists. "
                            "Please enter a different name."
                        )
                        st.stop()
            with st.spinner("Analyzing physics..."):
                try:
                    st.session_state.wagon_df = edited_wagon_df
                    st.session_state.tanks_df = edited_tanks_df
                    st.session_state.crosstrolly_df = edited_ct_df

                    tanks_list = edited_tanks_df.to_dict("records")
                    raw_config = edited_wagon_df.to_dict("records")

                    wagon_config = {}
                    for idx, row in enumerate(raw_config):
                        row_ci = {str(k).lower().strip(): v for k, v in row.items()}
                        try:
                            w_val = int(float(row_ci.get("wagon_no", 0) or 0))
                        except (ValueError, TypeError):
                            w_val = 0
                        if w_val == 0:
                            w_val = idx + 1
                        wname = f"Wagon_{w_val}"
                        w_row = (
                            row_ci.get("row_number", 1)
                            or row_ci.get("row number", 1)
                            or 1
                        )
                        wagon_config[wname] = {
                            "sf": float(
                                row_ci.get("superfast_speed", 0)
                                or row_ci.get("superfast speed", 0)
                                or 0.0
                            ),
                            "f": float(
                                row_ci.get("fast_speed", 0)
                                or row_ci.get("fast speed", 0)
                                or 0.0
                            ),
                            "s": float(
                                row_ci.get("slow_speed", 0)
                                or row_ci.get("slow speed", 0)
                                or 0.0
                            ),
                            "lift_time": float(
                                row_ci.get("lift_time", 0)
                                or row_ci.get("lift time", 0)
                                or 0.0
                            ),
                            "lower_time": float(
                                row_ci.get("lower_time", 0)
                                or row_ci.get("lower time", 0)
                                or 0.0
                            ),
                            "row": int(w_row),
                            "min_stn": int(
                                row_ci.get("minimum_station_no", 0)
                                or row_ci.get("minimum station no", 0)
                                or 0
                            ),
                            "max_stn": int(
                                row_ci.get("maximum_station_no", 0)
                                or row_ci.get("maximum station no", 0)
                                or 0
                            ),
                            "basic_pos": int(
                                row_ci.get("basic_position", 0)
                                or row_ci.get("basic position", 0)
                                or 0
                            ),
                            "length": float(
                                row_ci.get("wagon_length (mm)", 0)
                                or row_ci.get("wagon_length", 0)
                                or 0.0
                            ),
                            "buffer": float(
                                row_ci.get("safety_buffer (mm)", 0)
                                or row_ci.get("safety_buffer(mm)", 0)
                                or 0.0
                            ),
                            "size_factor": float(
                                row_ci.get("size factor", 1.0)
                                or row_ci.get("size_factor", 1.0)
                                or 1.0
                            ),
                            "occupy_factor": float(
                                row_ci.get("station_occupy_factor", 1.0)
                                or row_ci.get("station occupy factor", 1.0)
                                or 1.0
                            ),
                        }

                    sequence_data = VAdvanced16.generate_sequence_from_data(
                        tanks_data=tanks_list,
                        config=wagon_config,
                        num_loads=total_loads,
                        n_flightbars=int(n_flightbars),
                        verbose=False,
                    )

                    if sequence_data and len(sequence_data) > 1:
                        headers = sequence_data[0]
                        rows = sequence_data[1:]
                        seq_df = pd.DataFrame(rows, columns=headers)
                        st.session_state.results = seq_df
                        seq_df.to_csv(
                            datafiles_path / "_cache_results.csv", index=False
                        )
                        edited_tanks_df.to_csv(
                            datafiles_path / "_cache_tanks.csv", index=False
                        )
                        with open(datafiles_path / "_cache_meta.txt", "w") as f:
                            f.write(str(st.session_state.max_cycle_time))

                        try:
                            seq_list_for_dip = [headers] + rows
                            dip_data = VAdvanced16.calculate_actual_dip_times(
                                tanks_list,
                                seq_list_for_dip,
                                max_cycle_time=st.session_state.max_cycle_time,
                            )
                            dip_df_save = (
                                pd.DataFrame(dip_data) if dip_data else pd.DataFrame()
                            )
                        except Exception:
                            dip_df_save = pd.DataFrame()

                        current_user = (
                            st.session_state.user.get("email")
                            if st.session_state.get("user")
                            else None
                        )
                        if MONGO_AVAILABLE:
                            with st.spinner("💾 Saving to MongoDB (TankFlowAi)..."):
                                db_result = mongo_db.save_all(
                                    config_name=st.session_state["config_name"],
                                    tanks_df=edited_tanks_df,
                                    wagon_df=edited_wagon_df,
                                    crosstrolly_df=edited_ct_df,
                                    sequence_df=seq_df,
                                    dip_df=dip_df_save,
                                    created_by=current_user,
                                )
                            if db_result["ok"]:
                                st.success(
                                    f"✅ Done! Generated {len(rows)} steps and saved as "
                                    f"**'{st.session_state['config_name']}'** in TankFlowAi DB. "
                                    f"See 'Execution' tab."
                                )
                            else:
                                st.success(
                                    f"✅ Done! Generated {len(rows)} steps. See 'Execution' tab."
                                )
                                st.warning(f"⚠️ DB save failed: {db_result['error']}")
                        else:
                            st.success(
                                f"✅ Done! Generated {len(rows)} steps. See 'Execution' tab."
                            )
                            st.info("ℹ️ mongo_db module not found — DB save skipped.")
                    else:
                        st.error("Empty sequence. Check Wagon Rows vs Station Rows.")
                except Exception as e:
                    st.error(f"Error during calculation: {str(e)}")
