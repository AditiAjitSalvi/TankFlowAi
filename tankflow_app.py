import streamlit as st
import pandas as pd
import os
import sys
import io
from pathlib import Path
from datetime import datetime
import plotly.express as px
import plotly.graph_objects as go

model_path = Path(__file__).parent
datafiles_path = Path(__file__).parent
sys.path.append(str(model_path))

try:
    import VAdvanced16
except ImportError:
    st.error("❌ Could not find `VAdvanced16.py` in the folder.")
    st.info("Current Directory: " + os.getcwd())
    st.stop()

st.set_page_config(
    page_title="Protovec | Advanced AI Industrial Scheduler",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
        color: #000000;
    }

    .main {
        background-color: #f8f9fa;
    }
    
    /* Header */
    .stHeader {
        background: #f1f4f9;
        padding: 0.8rem 1.5rem;
        border-radius: 6px;
        color: #1a335e;
        margin-bottom: 1rem;
        border-bottom: 2px solid #1e3c72;
    }
    
    .main-title {
        font-size: 1.2rem;
        font-weight: 800;
        margin: 0;
        letter-spacing: -0.2px;
        color: #1a335e;
    }
    
    .sub-title {
        font-size: 0.85rem;
        opacity: 0.8;
        font-weight: 400;
        color: #444;
    }

    /* Cards */
    .stMetric {
        background-color: #ffffff;
        padding: 1rem;
        border-radius: 8px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        border: 1px solid #ddd;
    }
    
    /* Buttons */
    .stButton>button {
        border-radius: 8px;
        font-weight: 600;
        padding: 0.6rem 2rem;
        transition: all 0.3s ease;
    }
    
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    }

    /* Sidebar */
    section[data-test="stSidebar"] {
        background: #ffffff;
        border-right: 1px solid #e2e8f0;
    }
    
    /* Navigation buttons in sidebar */
    .nav-btn {
        width: 100%;
        text-align: left;
        padding: 12px 16px;
        border-radius: 8px;
        margin: 4px 0;
        font-weight: 500;
        background: transparent;
        border: none;
        cursor: pointer;
    }
    
    .nav-btn:hover {
        background: #f1f5f9;
    }
    
    .nav-btn.active {
        background: #1e3c72;
        color: white;
    }

    /* Data Editor Center Alignment */
    [data-testid="stDataFrame"] div, [data-testid="stDataFrame"] span {
        text-align: center !important;
        justify-content: center !important;
    }
    
    div[data-testid="stDataEditor"] div, div[data-testid="stDataEditor"] span {
        text-align: center !important;
        justify-content: center !important;
    }
    
    .glideDataEditor-container div {
        text-align: center !important;
    }
    
    /* All text should be black */
    * {
        color: #000000 !important;
    }
    
    /* Titles and headers */
    h1, h2, h3, h4, h5, h6 {
        color: #1a335e !important;
    }
    
    /* Metric styling */
    div[data-testid="stMetricValue"] {
        color: #000000 !important;
    }
    
    /* Sidebar text */
    section[data-test="stSidebar"] * {
        color: #000000 !important;
    }
</style>
""",
    unsafe_allow_html=True,
)

if "wagon_df" not in st.session_state:
    st.session_state.wagon_df = pd.DataFrame(
        columns=[
            "Plant_ID",
            "Row_Number",
            "Wagon_No",
            "Superfast_Speed",
            "Fast_Speed",
            "Slow_Speed",
            "Lift_Time",
            "Lower_Time",
            "Minimum_Station_No",
            "Maximum_Station_No",
            "Basic_Position",
            "Wagon_Length (mm)",
            "Safety_Buffer (mm)",
            "Size Factor",
            "Station_Occupy_Factor",
        ]
    )

if "tanks_df" not in st.session_state:
    st.session_state.tanks_df = pd.DataFrame(
        columns=[
            "project_id",
            "station_no",
            "process_name",
            "critical_status",
            "distance_mm",
            "dip_time_sec",
            "min_dip_time_sec",
            "max_dip_time_sec",
            "Row",
            "station_type",
        ]
    )

if "crosstrolly_df" not in st.session_state:
    st.session_state.crosstrolly_df = pd.DataFrame(
        columns=[
            "ID",
            "Plant_ID",
            "CrossTrolleyNo",
            "Row1StationNo",
            "Row2StationNo",
            "Speed",
        ]
    )

if "results" not in st.session_state:
    st.session_state.results = None

if "max_cycle_time" not in st.session_state:
    st.session_state.max_cycle_time = 324.0

if "ct_time" not in st.session_state:
    st.session_state.ct_time = 25.0

if "nav_selection" not in st.session_state:
    st.session_state.nav_selection = "Data Upload"


def render_sidebar():
    with st.sidebar:
        st.markdown("### Navigation")

        nav_options = [
            ("📤", "Data Upload"),
            ("📊", "Result Dashboard"),
            ("📋", "Sequence"),
            ("🧪", "Dip Analysis"),
        ]

        for icon, label in nav_options:
            is_active = st.session_state.nav_selection == label
            if st.button(
                f"{icon}  {label}", key=f"nav_{label}", use_container_width=True
            ):
                st.session_state.nav_selection = label
                st.rerun()

        st.markdown("---")

        st.markdown("### 🚀 Run Engine")

        total_loads = st.number_input(
            "Number of Real Loads", min_value=1, value=10, step=1, key="run_loads"
        )
        n_flightbars = st.number_input(
            "Number of FlightBars", min_value=1, value=3, step=1, key="run_fb"
        )

        if st.button(
            "▶️ START PHYSICS CALCULATION",
            type="primary",
            use_container_width=True,
            key="run_engine_btn",
        ):
            with st.spinner("Analyzing physics..."):
                try:
                    tanks_list = st.session_state.tanks_df.to_dict("records")
                    raw_config = st.session_state.wagon_df.to_dict("records")

                    wagon_config = {}
                    for idx, row in enumerate(raw_config):
                        row_ci = {str(k).lower().strip(): v for k, v in row.items()}
                        try:
                            w_val = int(float(row_ci.get("wagon_no", 0) or 0))
                        except (ValueError, TypeError):
                            w_val = 0
                        if w_val == 0:
                            w_val = idx + 1
                        name = f"Wagon_{w_val}"
                        w_row = (
                            row_ci.get("row_number", 1)
                            or row_ci.get("row number", 1)
                            or 1
                        )
                        wagon_config[name] = {
                            "sf": float(
                                row_ci.get("superfast_speed", 0)
                                or row_ci.get("superfast speed", 0)
                            ),
                            "f": float(
                                row_ci.get("fast_speed", 0)
                                or row_ci.get("fast speed", 0)
                            ),
                            "s": float(
                                row_ci.get("slow_speed", 0)
                                or row_ci.get("slow speed", 0)
                            ),
                            "lift_time": float(
                                row_ci.get("lift_time", 0) or row_ci.get("lift time", 0)
                            ),
                            "lower_time": float(
                                row_ci.get("lower_time", 0)
                                or row_ci.get("lower time", 0)
                            ),
                            "row": int(w_row),
                            "min_stn": int(
                                row_ci.get("minimum_station_no", 0)
                                or row_ci.get("minimum station no", 0)
                            ),
                            "max_stn": int(
                                row_ci.get("maximum_station_no", 0)
                                or row_ci.get("maximum station no", 0)
                            ),
                            "basic_pos": int(
                                row_ci.get("basic_position", 0)
                                or row_ci.get("basic position", 0)
                            ),
                            "length": float(
                                row_ci.get("wagon_length (mm)", 0)
                                or row_ci.get("wagon_length", 0)
                                or 0
                            ),
                            "buffer": float(
                                row_ci.get("safety_buffer (mm)", 0)
                                or row_ci.get("safety_buffer(mm)", 0)
                                or 0
                            ),
                            "size_factor": float(
                                row_ci.get("size factor", 1.0)
                                or row_ci.get("size_factor", 1.0)
                            ),
                            "occupy_factor": float(
                                row_ci.get("station_occupy_factor", 1.0)
                                or row_ci.get("station occupy factor", 1.0)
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
                        st.session_state.results = pd.DataFrame(rows, columns=headers)
                        st.success(f"✅ Done! Generated {len(rows)} steps.")
                        st.session_state.nav_selection = "Result Dashboard"
                        st.rerun()
                    else:
                        st.error("Empty sequence. Check Wagon Rows vs Station Rows.")
                except Exception as e:
                    st.error(f"Error: {str(e)}")

        st.markdown("---")
        st.caption("Protovec v16.0 | © 2026")


def render_data_upload():
    st.markdown("### 🚀 Step 1: Run Engine")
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
            "▶️ START PHYSICS CALCULATION", type="primary", use_container_width=True
        )

    if run_button:
        with st.spinner("Analyzing physics..."):
            try:
                tanks_list = st.session_state.tanks_df.to_dict("records")
                raw_config = st.session_state.wagon_df.to_dict("records")

                wagon_config = {}
                for idx, row in enumerate(raw_config):
                    row_ci = {str(k).lower().strip(): v for k, v in row.items()}
                    try:
                        w_val = int(float(row_ci.get("wagon_no", 0) or 0))
                    except (ValueError, TypeError):
                        w_val = 0
                    if w_val == 0:
                        w_val = idx + 1
                    name = f"Wagon_{w_val}"
                    w_row = (
                        row_ci.get("row_number", 1) or row_ci.get("row number", 1) or 1
                    )
                    wagon_config[name] = {
                        "sf": float(
                            row_ci.get("superfast_speed", 0)
                            or row_ci.get("superfast speed", 0)
                        ),
                        "f": float(
                            row_ci.get("fast_speed", 0) or row_ci.get("fast speed", 0)
                        ),
                        "s": float(
                            row_ci.get("slow_speed", 0) or row_ci.get("slow speed", 0)
                        ),
                        "lift_time": float(
                            row_ci.get("lift_time", 0) or row_ci.get("lift time", 0)
                        ),
                        "lower_time": float(
                            row_ci.get("lower_time", 0) or row_ci.get("lower time", 0)
                        ),
                        "row": int(w_row),
                        "min_stn": int(
                            row_ci.get("minimum_station_no", 0)
                            or row_ci.get("minimum station no", 0)
                        ),
                        "max_stn": int(
                            row_ci.get("maximum_station_no", 0)
                            or row_ci.get("maximum station no", 0)
                        ),
                        "basic_pos": int(
                            row_ci.get("basic_position", 0)
                            or row_ci.get("basic position", 0)
                        ),
                        "length": float(
                            row_ci.get("wagon_length (mm)", 0)
                            or row_ci.get("wagon_length", 0)
                            or 0
                        ),
                        "buffer": float(
                            row_ci.get("safety_buffer (mm)", 0)
                            or row_ci.get("safety_buffer(mm)", 0)
                            or 0
                        ),
                        "size_factor": float(
                            row_ci.get("size factor", 1.0)
                            or row_ci.get("size_factor", 1.0)
                        ),
                        "occupy_factor": float(
                            row_ci.get("station_occupy_factor", 1.0)
                            or row_ci.get("station occupy factor", 1.0)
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
                    st.session_state.results = pd.DataFrame(rows, columns=headers)
                    st.success(f"✅ Done! Generated {len(rows)} steps.")
                else:
                    st.error("Empty sequence. Check Wagon Rows vs Station Rows.")
            except Exception as e:
                st.error(f"Error: {str(e)}")

    st.divider()

    st.markdown("### 🚂 Step 2: Wagon Settings")
    edited_wagon_df = st.data_editor(
        st.session_state.wagon_df,
        num_rows="dynamic",
        use_container_width=True,
        height=200,
        key="wagon_editor_stacked",
        column_config={
            "Plant_ID": st.column_config.NumberColumn(step=1),
            "Row_Number": st.column_config.NumberColumn(step=1),
            "Wagon_No": st.column_config.NumberColumn(step=1),
            "Minimum_Station_No": st.column_config.NumberColumn(step=1),
            "Maximum_Station_No": st.column_config.NumberColumn(step=1),
            "Basic_Position": st.column_config.NumberColumn(step=1),
        },
    )

    ca1, ca2 = st.columns(2)
    with ca1:
        wagon_file = st.file_uploader(
            "Upload Wagon CSV",
            type=["csv"],
            key="up_wagon",
            label_visibility="collapsed",
        )
        if wagon_file:
            file_hash = hash(wagon_file.getvalue())
            if st.session_state.get("last_wagon_hash") != file_hash:
                st.session_state.last_wagon_hash = file_hash
                df = pd.read_csv(wagon_file)
                st.session_state.wagon_df = df
                df.to_csv(datafiles_path / "wagon_config.csv", index=False)
                st.rerun()
    with ca2:
        if st.button("💾 SAVE WAGON CONFIG", use_container_width=True):
            st.session_state.wagon_df = edited_wagon_df
            edited_wagon_df.to_csv(datafiles_path / "wagon_config.csv", index=False)
            st.success("Wagons Saved!")

    st.divider()

    st.markdown("### 📍 Step 3: Station Data")
    edited_tanks_df = st.data_editor(
        st.session_state.tanks_df,
        num_rows="dynamic",
        use_container_width=True,
        height=250,
        key="tanks_editor_stacked",
        column_config={
            "station_no": st.column_config.NumberColumn(step=1),
            "dip_time_sec": st.column_config.NumberColumn(
                label="Target Dip (s)", step=1
            ),
            "min_dip_time_sec": st.column_config.NumberColumn(
                label="Min Dip (s)", step=1
            ),
            "max_dip_time_sec": st.column_config.NumberColumn(
                label="Max Dip (s)", step=1
            ),
            "Row": st.column_config.NumberColumn(step=1),
        },
    )

    cb1, cb2 = st.columns(2)
    with cb1:
        tanks_file = st.file_uploader(
            "Upload Station CSV",
            type=["csv"],
            key="up_tanks",
            label_visibility="collapsed",
        )
        if tanks_file:
            file_hash = hash(tanks_file.getvalue())
            if st.session_state.get("last_tanks_hash") != file_hash:
                st.session_state.last_tanks_hash = file_hash
                df = pd.read_csv(tanks_file)
                st.session_state.tanks_df = df
                df.to_csv(datafiles_path / "tanks_csv.csv", index=False)
                st.rerun()
    with cb2:
        if st.button("💾 SAVE STATION DATA", use_container_width=True):
            st.session_state.tanks_df = edited_tanks_df
            edited_tanks_df.to_csv(datafiles_path / "tanks_csv.csv", index=False)
            st.success("Stations Saved!")

    st.divider()

    st.markdown("### 🔀 Step 4: Crosstrolley Data")
    edited_ct_df = st.data_editor(
        st.session_state.crosstrolly_df,
        num_rows="dynamic",
        use_container_width=True,
        height=200,
        key="crosstrolly_editor_stacked",
        column_config={
            "ID": st.column_config.NumberColumn(step=1),
            "Plant_ID": st.column_config.NumberColumn(step=1),
            "CrossTrolleyNo": st.column_config.NumberColumn(step=1),
            "Row1StationNo": st.column_config.NumberColumn(step=1),
            "Row2StationNo": st.column_config.NumberColumn(step=1),
            "Speed": st.column_config.NumberColumn(format="%.1f"),
        },
    )

    cc1, cc2 = st.columns(2)
    with cc1:
        ct_file = st.file_uploader(
            "Upload Crosstrolley CSV",
            type=["csv"],
            key="up_ct",
            label_visibility="collapsed",
        )
        if ct_file:
            file_hash = hash(ct_file.getvalue())
            if st.session_state.get("last_ct_hash") != file_hash:
                st.session_state.last_ct_hash = file_hash
                df = pd.read_csv(ct_file)
                st.session_state.crosstrolly_df = df
                df.to_csv(datafiles_path / "CrosstrollyMaster.csv", index=False)
                st.rerun()
    with cc2:
        if st.button("💾 SAVE CROSSTROLLEY DATA", use_container_width=True):
            st.session_state.crosstrolly_df = edited_ct_df
            edited_ct_df.to_csv(datafiles_path / "CrosstrollyMaster.csv", index=False)
            st.success("Crosstrolleys Saved!")

    st.divider()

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
                                "Process": curr_group[0].get("process_name"),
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
                        "Process": curr_group[0].get("process_name"),
                        "Stations": ", ".join(
                            [str(t.get("station_no")) for t in curr_group]
                        ),
                        "Count": len(curr_group),
                        "Logic": "Load Balancing"
                        if len(curr_group) > 1
                        else "Single Tank",
                    }
                )
            st.table(pd.DataFrame(summary_data))
            st.caption(
                "When multiple stations have the same process name consecutively, the engine distributes loads across them to increase throughput."
            )


def render_result_dashboard():
    st.markdown("## 📊 Result Dashboard")

    if st.session_state.results is None:
        st.info(
            "No sequence generated yet. Please configure and run the engine in the 'Data Upload' tab."
        )
        return

    df = st.session_state.results.copy()

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Steps", len(df))
    with col2:
        max_time = df["AccumulatedTime"].max() if "AccumulatedTime" in df.columns else 0
        st.metric("Total Time", f"{max_time:.1f}s")
    with col3:
        unique_loads = df["LoadID"].nunique() if "LoadID" in df.columns else 0
        st.metric("Loads Processed", unique_loads)
    with col4:
        avg_travel = df["TravelTime"].mean() if "TravelTime" in df.columns else 0
        st.metric("Avg Travel Time", f"{avg_travel:.1f}s")

    st.divider()

    col_a, col_b = st.columns(2)

    with col_a:
        st.markdown("### 📈 Command Distribution")
        if "Command" in df.columns:
            cmd_counts = df["Command"].value_counts()
            fig = px.pie(
                values=cmd_counts.values, names=cmd_counts.index, title="Commands"
            )
            st.plotly_chart(fig, use_container_width=True)

    with col_b:
        st.markdown("### 🚂 Wagon Usage")
        if "Wagon" in df.columns:
            wagon_counts = df["Wagon"].value_counts()
            fig = px.bar(
                x=wagon_counts.index,
                y=wagon_counts.values,
                title="Steps per Wagon",
                labels={"x": "Wagon", "y": "Steps"},
            )
            st.plotly_chart(fig, use_container_width=True)

    st.divider()
    st.subheader("📋 Sequence Preview")
    st.dataframe(df.head(50), use_container_width=True, height=300)


def render_sequence():
    st.markdown("## 📋 Sequence View")

    if st.session_state.results is None:
        st.info("No sequence generated yet. Please configure and run the engine first.")
        return

    df = st.session_state.results.copy()

    show_steady_exec = st.checkbox(
        "🔍 Analyze Steady-State Loads Only (Hide Warmups & Empty Moves)", value=False
    )

    if show_steady_exec:

        def is_steady_val(lid):
            try:
                val = int(str(lid).replace("L", ""))
                return 0 < val < 100
            except:
                return False

        df = df[df["LoadID"].apply(is_steady_val)].copy()
        df = df[
            df["Command"]
            .str.strip()
            .str.upper()
            .isin(["GET FROM", "PUT ON", "WAIT FOR SEC"])
        ].copy()

    rename_map = {
        "PROJECT ID": "PROJECT ID",
        "Program ID": "Program ID",
        "Wagon": "Wagon Number",
        "Command": "Instruction",
        "Step No": "Instruction Sr No",
        "Value": "Instruction Value",
        "LoadID": "LOAD_NO",
        "FlightBar": "FlightBar",
        "AccumulatedTime": "ACCUMULATED TIME",
    }

    cols_to_use = [c for c in rename_map.keys() if c in df.columns]
    display_df = df[cols_to_use].rename(columns=rename_map)

    st.dataframe(display_df, use_container_width=True, height=600, hide_index=True)

    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "📥 Download Sequence (CSV)",
        csv,
        f"sequence_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
        "text/csv",
    )


def render_dip_analysis():
    st.markdown("## 🧪 Dip Analysis")

    if st.session_state.results is None:
        st.warning("Please generate a sequence in the 'Data Upload' tab first.")
        return

    df = st.session_state.results.copy()
    df["AccumulatedTime"] = pd.to_numeric(df["AccumulatedTime"], errors="coerce")
    df["TravelTime"] = pd.to_numeric(df["TravelTime"], errors="coerce")
    if "WaitTime" in df.columns:
        df["WaitTime"] = pd.to_numeric(df["WaitTime"], errors="coerce")
    else:
        df["WaitTime"] = 0.0

    st.divider()

    show_steady_only = st.checkbox(
        "🔍 Analyze Steady-State Only (Hide Warmups 900+ and Post-Warmups 100+)",
        value=True,
    )

    dip_df = pd.DataFrame()
    lead_times = []
    bottleneck_val = st.session_state.max_cycle_time
    actual_cycle_time = 0.0
    cycle_times = []

    st.subheader("🧪 Actual Dip Time Analytics")
    try:
        tanks_list = st.session_state.tanks_df.to_dict("records")
        seq_list = [
            st.session_state.results.columns.tolist()
        ] + st.session_state.results.values.tolist()

        dip_data = VAdvanced16.calculate_actual_dip_times(
            tanks_list, seq_list, max_cycle_time=st.session_state.max_cycle_time
        )

        if dip_data:
            dip_df_all = pd.DataFrame(dip_data)

            if show_steady_only:

                def is_steady_str(lid):
                    try:
                        val = int(str(lid).replace("L", ""))
                        return 0 < val < 100
                    except:
                        return False

                dip_df = dip_df_all[dip_df_all["LoadID"].apply(is_steady_str)].copy()
            else:
                dip_df = dip_df_all.copy()

            if not dip_df.empty:
                dip_df["Actual Dip"] = pd.to_numeric(
                    dip_df["Actual Dip"], errors="coerce"
                )
                dip_df["DipIn Time"] = pd.to_numeric(
                    dip_df["DipIn Time"], errors="coerce"
                )
                dip_df["DipOut Time"] = pd.to_numeric(
                    dip_df["DipOut Time"], errors="coerce"
                )

                actual_cycle_time = 0.0
                cycle_times = []
                unload_stn = dip_df["Station No"].max()
                last_stn_df = dip_df[dip_df["Station No"] == unload_stn].sort_values(
                    "DipOut Time"
                )
                if len(last_stn_df) > 1:
                    u_times = last_stn_df["DipOut Time"].tolist()
                    cycle_times = [
                        u_times[i] - u_times[i - 1] for i in range(1, len(u_times))
                    ]
                    actual_cycle_time = sum(cycle_times) / len(cycle_times)
                else:
                    actual_cycle_time = st.session_state.max_cycle_time

                lead_times = []
                for lid in dip_df["LoadID"].unique():
                    load_events = dip_df[dip_df["LoadID"] == lid]
                    if not load_events.empty:
                        lt = (
                            load_events["DipOut Time"].max()
                            - load_events["DipIn Time"].min()
                        )
                        lead_times.append(lt)
                avg_lead_time = sum(lead_times) / len(lead_times) if lead_times else 0.0

                bottleneck_val = st.session_state.max_cycle_time
                avg_actual_dip = dip_df["Actual Dip"].mean()

                kp3, kp4, kp5, kp6 = st.columns(4)
                with kp3:
                    st.metric("Actual Cycle Time", f"{actual_cycle_time:.1f}s")
                with kp4:
                    st.metric("Target Cycle Time", f"{bottleneck_val:.1f}s")
                with kp5:
                    st.metric("Avg. Lead Time", f"{avg_lead_time:.1f}s")
                with kp6:
                    throughput = (
                        (3600 / actual_cycle_time) if actual_cycle_time > 0 else 0
                    )
                    st.metric("Throughput", f"{throughput:.1f} L/hr")

                st.divider()

                st.subheader("📐 Dip Time Uniformity Analysis")
                if not dip_df.empty:
                    uniform_df = (
                        dip_df.groupby(["Station No", "Station Name"])
                        .agg(
                            {
                                "LoadID": "count",
                                "Target Dip": "first",
                                "Max Dip (s)": "first",
                                "Actual Dip": ["min", "max", "mean"],
                            }
                        )
                        .reset_index()
                    )

                    uniform_df.columns = [
                        "Station No",
                        "Station",
                        "Loads",
                        "Target Allowed (s)",
                        "Max Allowed (s)",
                        "Min Actual (s)",
                        "Max Actual (s)",
                        "Mean Actual (s)",
                    ]
                    uniform_df["Spread"] = (
                        uniform_df["Max Actual (s)"] - uniform_df["Min Actual (s)"]
                    )

                    def check_uniform(row):
                        spread = row["Spread"]
                        if spread < 1.0:
                            return "✓ Yes"
                        else:
                            dev = spread / 2
                            return f"X No (±{dev:.1f} s)"

                    uniform_df["Uniform?"] = uniform_df.apply(check_uniform, axis=1)

                    def style_uniform(row):
                        if "X No" in str(row["Uniform?"]):
                            return ["background-color: #4a2b2b; color: #ff9999"] * len(
                                row
                            )
                        return [""] * len(row)

                    st.dataframe(
                        uniform_df.style.apply(style_uniform, axis=1),
                        use_container_width=True,
                        hide_index=True,
                    )

                st.divider()

                st.subheader("📊 Chronological Dip Log")
                display_cols = [
                    "FlightBar",
                    "Station Name",
                    "DipIn Time",
                    "DipOut Time",
                    "Actual Dip",
                    "Min Dip (s)",
                    "Max Dip (s)",
                    "Target Dip",
                    "Variance",
                    "Status",
                ]
                display_cols = [c for c in display_cols if c in dip_df.columns]
                st.dataframe(
                    dip_df[display_cols], use_container_width=True, hide_index=True
                )

                csv_dip = dip_df.to_csv(index=False).encode("utf-8")
                st.download_button(
                    "📥 Download Dip Log (CSV)",
                    csv_dip,
                    f"dip_log_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                    "text/csv",
                )

                st.divider()

                s1, s2, s3 = st.columns(3)
                with s1:
                    pass_count = (
                        len(dip_df[dip_df["Status"] == "✅ PASS"])
                        if "Status" in dip_df.columns
                        else 0
                    )
                    st.metric("✅ PASS", pass_count)
                with s2:
                    warn_count = (
                        len(dip_df[dip_df["Status"] == "⚠️ WARN"])
                        if "Status" in dip_df.columns
                        else 0
                    )
                    st.metric("⚠️ WARN", warn_count)
                with s3:
                    fail_count = (
                        len(dip_df[dip_df["Status"] == "❌ FAIL"])
                        if "Status" in dip_df.columns
                        else 0
                    )
                    st.metric("❌ FAIL", fail_count)

                st.divider()

                st.subheader("🏁 FlightBar Cycle Summary")
                if lead_times:
                    stats_rows = []
                    for i, fb in enumerate(dip_df["FlightBar"].unique()):
                        fb_df = dip_df[dip_df["FlightBar"] == fb]
                        entry = fb_df["DipIn Time"].min()
                        exit_t = fb_df["DipOut Time"].max()
                        stats_rows.append(
                            {
                                "FlightBar": fb,
                                "Entry Time (s)": entry,
                                "Exit Time (s)": exit_t,
                                "Load Cycle Time (s)": lead_times[i]
                                if i < len(lead_times)
                                else 0.0,
                            }
                        )
                    st.dataframe(
                        pd.DataFrame(stats_rows),
                        use_container_width=True,
                        hide_index=True,
                    )

                    st.divider()

                    st.subheader("🔍 Bottleneck Insights & Recommendations")
                    summary_df = dip_df.copy()
                    summary_df["Variance_Val"] = pd.to_numeric(
                        summary_df["Variance"].str.replace("s", ""), errors="coerce"
                    )
                    avg_var_by_stn = (
                        summary_df.groupby(["Station No", "Station Name"])[
                            "Variance_Val"
                        ]
                        .mean()
                        .reset_index()
                    )
                    bad_stns = avg_var_by_stn[avg_var_by_stn["Variance_Val"] > 10.0]

                    if not bad_stns.empty:
                        bottlenecks = []
                        for _, row in bad_stns.iterrows():
                            stn_no = row["Station No"]
                            proc_name = row["Station Name"]
                            stn_idx = -1
                            for i, t in enumerate(tanks_list):
                                if str(t.get("station_no")) == str(stn_no):
                                    stn_idx = i
                                    break

                            if stn_idx != -1 and stn_idx < len(tanks_list) - 1:
                                next_p = tanks_list[stn_idx + 1].get("process_name")
                                next_tank_count = sum(
                                    1
                                    for t in tanks_list
                                    if t.get("process_name") == next_p
                                )
                                cur_tank_count = sum(
                                    1
                                    for t in tanks_list
                                    if t.get("process_name") == proc_name
                                )

                                msg = f"⚠️ **{proc_name}** (Stn {stn_no}) is stalling. The Load is waiting for **{next_p}** to clear. Add another **{next_p}** buffer tank."
                                if next_tank_count < cur_tank_count:
                                    msg += " (Pipeline narrowing detected)."
                                bottlenecks.append(msg)

                        for b in sorted(list(set(bottlenecks))):
                            st.warning(b)
                    else:
                        st.success(
                            "✅ **No major bottlenecks detected!** Your current station layout satisfies the process requirements at this load count."
                        )

                st.divider()

                st.subheader("⚙️ Wagon Efficiency & Utilization")

                total_horizon = df["AccumulatedTime"].max()
                if total_horizon and total_horizon > 0:
                    util_data = []
                    for wagon in sorted(df["Wagon"].unique()):
                        wagon_df = df[df["Wagon"] == wagon]
                        busy_time = wagon_df[
                            ~wagon_df["Command"].str.contains("WAIT", na=False)
                        ]["TravelTime"].sum()
                        util_percent = min(100.0, (busy_time / total_horizon) * 100)
                        util_data.append(
                            {
                                "Wagon": wagon,
                                "Utilization %": util_percent,
                                "Working Time (s)": busy_time,
                            }
                        )

                    if util_data:
                        util_df = pd.DataFrame(util_data)
                        u_col1, u_col2 = st.columns([2, 1])
                        with u_col1:
                            fig_util = px.bar(
                                util_df,
                                x="Wagon",
                                y="Utilization %",
                                text_auto=".1f",
                                color="Wagon",
                                title=f"Wagon Utilization (Total Horizon: {total_horizon:.1f}s)",
                                range_y=[0, 105],
                            )
                            st.plotly_chart(fig_util, use_container_width=True)
                        with u_col2:
                            st.dataframe(
                                util_df, use_container_width=True, hide_index=True
                            )
                    else:
                        st.warning(
                            "No utilization data could be calculated from the sequence."
                        )
                else:
                    st.info(
                        "Waiting for simulation results to calculate utilization..."
                    )

                st.divider()

                st.subheader("⏱️ Cycle Time per Load Pair")
                if len(cycle_times) > 0:
                    pair_labels = [
                        f"L{i}→L{i + 1}" for i in range(1, len(cycle_times) + 1)
                    ]
                    ct_df = pd.DataFrame(
                        {"Load Pair": pair_labels, "Cycle Time (s)": cycle_times}
                    )

                    fig_ct = px.bar(
                        ct_df,
                        x="Load Pair",
                        y="Cycle Time (s)",
                        text_auto=".1f",
                        title="Inter-Rack Cycle Time at Unload Station",
                    )
                    fig_ct.add_hline(
                        y=bottleneck_val,
                        line_dash="dash",
                        line_color="red",
                        annotation_text="Target Cycle Time",
                    )
                    st.plotly_chart(fig_ct, use_container_width=True)

                st.divider()

                st.subheader("🌊 Way-Time Diagram (Load x Station)")
                if not dip_df.empty:
                    fig_way_load = go.Figure()

                    unique_loads = sorted(dip_df["LoadID"].unique())
                    colors = px.colors.qualitative.Plotly
                    load_to_color = {
                        lid: colors[i % len(colors)]
                        for i, lid in enumerate(unique_loads)
                    }

                    for lid in unique_loads:
                        fb_df = dip_df[dip_df["LoadID"] == lid]
                        for _, row in fb_df.iterrows():
                            stn_name = row["Station Name"]
                            start_t = row["DipIn Time"]
                            end_t = row["DipOut Time"]

                            if (
                                pd.notnull(start_t)
                                and pd.notnull(end_t)
                                and end_t > start_t
                            ):
                                fig_way_load.add_trace(
                                    go.Scatter(
                                        x=[start_t, end_t, end_t, start_t, start_t],
                                        y=[
                                            stn_name,
                                            stn_name,
                                            stn_name,
                                            stn_name,
                                            stn_name,
                                        ],
                                        fill="toself",
                                        fillcolor=load_to_color[lid],
                                        line=dict(color=load_to_color[lid], width=1),
                                        name=f"Load {lid}",
                                        legendgroup=f"Load {lid}",
                                        showlegend=False,
                                        mode="lines",
                                    )
                                )
                                fig_way_load.add_trace(
                                    go.Scatter(
                                        x=[start_t, end_t],
                                        y=[stn_name, stn_name],
                                        mode="lines",
                                        line=dict(color=load_to_color[lid], width=15),
                                        name=f"Load {lid}",
                                        legendgroup=f"Load {lid}",
                                        showlegend=False,
                                    )
                                )

                    for lid in unique_loads:
                        fig_way_load.add_trace(
                            go.Scatter(
                                x=[None],
                                y=[None],
                                mode="lines",
                                line=dict(color=load_to_color[lid], width=10),
                                name=f"Load {lid}",
                                legendgroup=f"Load {lid}",
                            )
                        )

                    num_l = len(unique_loads)
                    title_text = f"Way-Time Line Diagram for {num_l} Loads ({actual_cycle_time:.0f}s Inter-Rack Cycle Time)"
                    fig_way_load.update_layout(
                        title=title_text,
                        xaxis_title="Time (s)",
                        yaxis_title="Station",
                        height=600,
                        template="plotly_dark",
                        showlegend=True,
                    )
                    st.plotly_chart(fig_way_load, use_container_width=True)

                st.divider()

                st.subheader("📈 Wagon Execution Path (Stacked View)")
                df["Value_Numeric"] = pd.to_numeric(df["Value"], errors="coerce")
                plot_df = df.dropna(subset=["Value_Numeric"]).copy()

                def get_action_label(row):
                    t = f"{float(row['AccumulatedTime']):.1f}"
                    cmd = str(row["Command"]).upper()
                    if "GET" in cmd or "LOAD" in cmd:
                        return f"{t}<br>↑"
                    elif "PUT" in cmd or "UNLOAD" in cmd:
                        return f"{t}<br>↓"
                    elif "RETURN" in cmd:
                        return "🏠"
                    else:
                        return ""

                plot_df["ActionLabel"] = plot_df.apply(get_action_label, axis=1)

                unique_wagons = sorted(plot_df["Wagon"].unique(), reverse=True)
                chart_height = 200 + (len(unique_wagons) * 160)

                fig2 = px.line(
                    plot_df,
                    x="AccumulatedTime",
                    y="Value_Numeric",
                    color="Wagon",
                    facet_row="Wagon",
                    markers=True,
                    line_shape="hv",
                    text="ActionLabel",
                    labels={"Value_Numeric": "Station", "AccumulatedTime": "Time (s)"},
                    title="Wagon Action Timeline (Individual Wagon Lanes)",
                    category_orders={"Wagon": unique_wagons},
                    height=chart_height,
                )

                fig2.update_traces(
                    textposition="top center",
                    textfont_size=11,
                    textfont_color="#cccccc",
                    marker=dict(size=9, line=dict(width=1, color="#1e3c72")),
                )

                fig2.update_yaxes(
                    matches=None,
                    showgrid=True,
                    tickmode="linear",
                    dtick=5,
                    zeroline=False,
                    gridcolor="#333",
                    tickfont=dict(color="#888"),
                )
                fig2.update_xaxes(
                    showgrid=True,
                    gridcolor="#333",
                    tickfont=dict(color="#888"),
                    rangeslider=dict(visible=False),
                )

                fig2.for_each_annotation(
                    lambda a: a.update(
                        text=f"<b>{a.text.split('=')[-1]}</b>",
                        font=dict(size=14, color="#ffffff"),
                    )
                )

                max_time = plot_df["AccumulatedTime"].max()
                dynamic_width = max(1200, int(max_time * 2.5))

                fig2.update_layout(
                    width=dynamic_width,
                    margin=dict(l=60, r=40, t=60, b=60),
                    plot_bgcolor="#0e1117",
                    paper_bgcolor="#0e1117",
                    font=dict(color="white"),
                    hovermode="x unified",
                    showlegend=True,
                    legend=dict(
                        orientation="h",
                        yanchor="bottom",
                        y=1.02,
                        xanchor="right",
                        x=1,
                        bgcolor="rgba(0,0,0,0)",
                        font=dict(color="white"),
                    ),
                )

                st.plotly_chart(
                    fig2, use_container_width=False, config={"displayModeBar": True}
                )

                st.markdown("---")

                st.subheader("🤖 AI Training Accuracy")
                epoch_csv = datafiles_path / "epoch_details.csv"
                if epoch_csv.exists():
                    accuracy_df = pd.read_csv(epoch_csv)
                    if not accuracy_df.empty:
                        last_row = accuracy_df.iloc[-1]
                        acc_col1, acc_col2, acc_col3 = st.columns(3)
                        with acc_col1:
                            st.metric("Final Epoch Accuracy", last_row["Accuracy (%)"])
                        with acc_col2:
                            st.metric("Final Epoch Collisions", last_row["Collisions"])
                        with acc_col3:
                            st.metric("Final Reward", last_row["Total_Reward"])

                        accuracy_df["Acc_Float"] = pd.to_numeric(
                            accuracy_df["Accuracy (%)"].str.replace("%", ""),
                            errors="coerce",
                        )
                        fig_acc = px.line(
                            accuracy_df,
                            x="Epoch",
                            y="Acc_Float",
                            title="PPO RL Agent Training Accuracy",
                            markers=True,
                        )
                        fig_acc.update_layout(
                            yaxis_title="Accuracy (%)", xaxis_title="Epoch (Episode)"
                        )
                        st.plotly_chart(fig_acc, use_container_width=True)
                    else:
                        st.info("Training records are empty.")
                else:
                    st.info("No AI training details found.")

        else:
            st.info("No dip events detected in the current sequence.")
    except Exception as dip_err:
        st.error(f"Dip Analytics Error: {dip_err}")


def main():
    render_sidebar()

    if st.session_state.nav_selection == "Data Upload":
        render_data_upload()
    elif st.session_state.nav_selection == "Result Dashboard":
        render_result_dashboard()
    elif st.session_state.nav_selection == "Sequence":
        render_sequence()
    elif st.session_state.nav_selection == "Dip Analysis":
        render_dip_analysis()


if __name__ == "__main__":
    main()
