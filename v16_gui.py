import streamlit as st
import pandas as pd
import os
import sys
import io
from pathlib import Path
from datetime import datetime
import plotly.express as px
import plotly.graph_objects as go
from openpyxl.utils import get_column_letter

# Add current folder to sys.path
model_path = Path(__file__).parent
datafiles_path = Path(__file__).parent
sys.path.append(str(model_path))

# Attempt to import VAdvanced16
try:
    import VAdvanced16
except ImportError:
    st.error(
        "❌ Could not find `VAdvanced16.py` in the folder. Please ensure the directory structure is correct."
    )
    st.info("Current Directory: " + os.getcwd())
    st.stop()

# Import MongoDB helper (TankFlowAi)
try:
    import mongo_db

    MONGO_AVAILABLE = True
except ImportError:
    MONGO_AVAILABLE = False


# Helper function for Excel Export
def to_excel(dfs_dict):
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        for sheet_name, df in dfs_dict.items():
            if df is not None:
                # Clean sheet name (max 31 chars, no special chars)
                clean_name = "".join(
                    [c for c in sheet_name if c.isalnum() or c in " _"]
                )[:31]

                # Write Title and Date to the top
                title_df = pd.DataFrame(
                    [
                        [f"REPORT: {sheet_name}"],
                        [f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"],
                        [""],  # Spacer
                    ]
                )
                title_df.to_excel(
                    writer, index=False, header=False, sheet_name=clean_name, startrow=0
                )

                # Write the actual data below
                df.to_excel(writer, index=False, sheet_name=clean_name, startrow=4)

                # Autofit columns (optional but nice)
                worksheet = writer.sheets[clean_name]
                for idx, col in enumerate(df.columns):
                    # Get max length of data in this column
                    series = df[col]
                    max_len = max(series.astype(str).map(len).max(), len(str(col))) + 2
                    col_letter = get_column_letter(idx + 1)
                    worksheet.column_dimensions[col_letter].width = min(max_len, 50)

    return output.getvalue()


# ==========================================
# PAGE CONFIGURATION
# ==========================================
st.set_page_config(
    page_title="Protovec | Advanced AI Industrial Scheduler",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==========================================
# CUSTOM STYLING (Premium Look)
# ==========================================
st.markdown(
    """
<style>
    /* Global Styles */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    .main {
        background-color: #f8f9fa;
    }
    
    /* Header */
    .stHeader {
        background: linear-gradient(90deg, #1e3c72 0%, #2a5298 100%);
        padding: 2rem;
        border-radius: 10px;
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
        color: #1a335e !important;
    }
    
    .stMetric label, .stMetric div {
        color: #1a335e !important;
    }
    
    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 24px;
        background-color: transparent;
    }

    .stTabs [data-baseweb="tab"] {
        height: 50px;
        white-space: pre-wrap;
        background-color: #fff;
        border-radius: 8px 8px 0px 0px;
        gap: 1px;
        padding-top: 10px;
        padding-bottom: 10px;
        border: 1px solid #eee;
        font-weight: 600;
    }

    .stTabs [aria-selected="true"] {
        background-color: #1e3c72 !important;
        color: white !important;
        border: none !important;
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

    /* Table/Data Editor Alignment */
    /* Target all div and span elements within the dataframe container to force center alignment */
    [data-testid="stDataFrame"] div, [data-testid="stDataFrame"] span {
        text-align: center !important;
        justify-content: center !important;
    }
    
    /* Ensure the data editor also adheres to center alignment */
    div[data-testid="stDataEditor"] div, div[data-testid="stDataEditor"] span {
        text-align: center !important;
        justify-content: center !important;
    }
    
    /* Center align the grid cells themselves */
    .glideDataEditor-container div {
        text-align: center !important;
    }
</style>
""",
    unsafe_allow_html=True,
)

# ==========================================
# SESSION STATE INITIALIZATION
# ==========================================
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

# ==========================================
# HEADER SECTION
# ==========================================
# Header block removed – static title/subtitle omitted

# Sidebar removed as requested
enable_collision = True
safe_dist = 0.0

# ==========================================
# MAIN INTERFACE - TABS
# ==========================================
tab1, tab2, tab3, tab4 = st.tabs(
    ["🏗️ Configuration", "📊 Execution", "🗂️ Analysis", "☁️ Saved Configs"]
)

# --- TAB 1: CONFIGURATION & EXECUTION ---
with tab1:
    # --- 1. Container for Run Engine (MOVED TO TOP UI but filled LATER) ---
    run_engine_container = st.container()

    st.divider()

    # --- 2. Wagon Configuration Section ---
    st.markdown("### 🚂 Step 2: Wagon Settings")
    edited_wagon_df = st.data_editor(
        st.session_state.wagon_df,
        num_rows="dynamic",
        use_container_width=True,
        height=200,  # Smaller fixed height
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

    # Unified Action Row for Wagons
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

    # --- 3. Station Data Section ---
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

    # Unified Action Row for Tanks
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

    # --- 4. Crosstrolley Data Section ---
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

    # Unified Action Row for Crosstrolley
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

    # --- 5. Load Balancing Preview ---
    with st.expander("📊 Step 5: Analyze Parallel Station Groups (Load Balancing)"):
        summary_data = []
        if not edited_tanks_df.empty:
            # Group consecutive stations with same process name (same logic as vADVANCED14)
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

    # --- POPULATE STEP 1 (RUN ENGINE) AT THE TOP ---
    with run_engine_container:
        st.markdown("### 🚀 Step 1: Run Engine")

        # ── Configuration Name (MongoDB key) ──────────────────────────────
        cfg_name_input = st.text_input(
            "📛 Configuration Name (unique key for saving to DB)",
            value=st.session_state.get("config_name", ""),
            placeholder="e.g.  Plant_A_Line1  or  ZincFabric_Setup3",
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
            st.write("")  # Spacer
            st.write("")  # Spacer
            run_button = st.button(
                "▶️ START PHYSICS CALCULATION", type="primary", use_container_width=True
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
                                    row_ci.get("lift_time", 0)
                                    or row_ci.get("lift time", 0)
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
                            seq_df = pd.DataFrame(rows, columns=headers)
                            st.session_state.results = seq_df

                            # ── Compute dip log immediately for DB save ────────
                            try:
                                seq_list_for_dip = [headers] + rows
                                dip_data = VAdvanced16.calculate_actual_dip_times(
                                    tanks_list,
                                    seq_list_for_dip,
                                    max_cycle_time=st.session_state.max_cycle_time,
                                )
                                dip_df_save = (
                                    pd.DataFrame(dip_data)
                                    if dip_data
                                    else pd.DataFrame()
                                )
                            except Exception:
                                dip_df_save = pd.DataFrame()

                            # ── Save all to MongoDB (TankFlowAi) ─────────────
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
                                    st.warning(
                                        f"⚠️ DB save failed: {db_result['error']}"
                                    )
                            else:
                                st.success(
                                    f"✅ Done! Generated {len(rows)} steps. See 'Execution' tab."
                                )
                                st.info(
                                    "ℹ️ mongo_db module not found — DB save skipped."
                                )
                        else:
                            st.error(
                                "Empty sequence. Check Wagon Rows vs Station Rows."
                            )
                    except Exception as e:
                        st.error(f"Error: {str(e)}")

# --- TAB 2: EXECUTION (RESULTS) ---
with tab2:
    if st.session_state.results is None:
        st.info(
            "No sequence generated yet. Please configure and run the engine in the 'Configuration' tab."
        )
    else:
        st.header("Generated Sequence")
        st.subheader("📋 Instruction Sequence")

        # --- NEW: Steady-State Filtering Checkbox (per screenshot) ---
        show_steady_exec = st.checkbox(
            "🔍 Analyze Steady-State Loads Only (Hide Warmups & Empty Moves)",
            value=False,
            help="Filters out IDs 900+ (Warmups) and 100+ (Post-Warmups) and empty moves.",
        )

        res_df = st.session_state.results.copy()

        # Filter logic
        if show_steady_exec:

            def is_steady_val(lid):
                try:
                    val = int(str(lid).replace("L", ""))
                    return 0 < val < 100
                except:
                    return False

            res_df = res_df[res_df["LoadID"].apply(is_steady_val)].copy()
            # Also hide 'Wait for sec' or non-material handling if 'Empty Moves' implies that
            res_df = res_df[
                res_df["Command"]
                .str.strip()
                .str.upper()
                .isin(["GET FROM", "PUT ON", "WAIT FOR SEC"])
            ].copy()

        # Rename columns to match screenshot
        rename_map = {
            "Wagon": "Wagon Number",
            "Command": "Instruction",
            "Step No": "Instruction Sr No",
            "LoadID": "LOAD_NO",
            "FlightBar": "FlightBar",
            "AccumulatedTime": "ACCUMULATED TIME",
        }

        # Ensure columns exist before renaming
        cols_to_use = [c for c in rename_map.keys() if c in res_df.columns]
        display_df = res_df[cols_to_use].rename(columns=rename_map)

        st.dataframe(display_df, use_container_width=True, height=600, hide_index=True)
        # ---------------------------------------------------

        st.divider()
        st.subheader("📊 Full Execution Plan (Reference)")

        # Color coding function
        def highlight_collision(row):
            if "CollisionFlag" in row.index:
                if row["CollisionFlag"] == "COLLISION":
                    return ["background-color: #ffcccc"] * len(row)
                elif row["CollisionFlag"] == "PROXIMITY":
                    return ["background-color: #fff4cc"] * len(row)
            return [""] * len(row)

        res_df = st.session_state.results
        st.dataframe(
            res_df.style.apply(highlight_collision, axis=1),
            use_container_width=True,
            height=500,
        )

        # Download results
        csv = res_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="📥 Download Sequence (CSV)",
            data=csv,
            file_name=f"sequence_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
            mime="text/csv",
        )

# --- TAB 3: ANALYSIS ---
with tab3:
    if st.session_state.results is None:
        st.warning("Please generate a sequence in the 'Execution' tab first.")
    else:
        df = st.session_state.results.copy()

        # Ensure numeric columns are actually numeric for calculations
        df["AccumulatedTime"] = pd.to_numeric(df["AccumulatedTime"], errors="coerce")
        df["TravelTime"] = pd.to_numeric(df["TravelTime"], errors="coerce")
        if "WaitTime" in df.columns:
            df["WaitTime"] = pd.to_numeric(df["WaitTime"], errors="coerce")
        else:
            df["WaitTime"] = 0.0

        st.divider()

        # --- NEW: Steady-State Filtering Toggle ---
        show_steady_only = st.checkbox(
            "🔍 Analyze Steady-State Only (Hide Warmups 900+ and Post-Warmups 100+)",
            value=True,
            help="Filters the analysis to show only real production loads (1, 2, 3...).",
        )

        # Initialize dip_df as empty to avoid scope errors in visualizations
        dip_df = pd.DataFrame()
        lead_times = []
        bottleneck_val = st.session_state.max_cycle_time
        actual_cycle_time = 0.0

        # NEW: Dip Time Analytics Section
        st.subheader("🧪 Actual Dip Time Analytics")
        try:
            # Prepare data for calculation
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

                    dip_df = dip_df_all[
                        dip_df_all["LoadID"].apply(is_steady_str)
                    ].copy()
                else:
                    dip_df = dip_df_all.copy()

                if not dip_df.empty:
                    # Ensure numeric conversion for calculations
                    dip_df["Actual Dip"] = pd.to_numeric(
                        dip_df["Actual Dip"], errors="coerce"
                    )
                    dip_df["DipIn Time"] = pd.to_numeric(
                        dip_df["DipIn Time"], errors="coerce"
                    )
                    dip_df["DipOut Time"] = pd.to_numeric(
                        dip_df["DipOut Time"], errors="coerce"
                    )

                    # --- 1. CALCULATE KPIs FROM DIP LOG ---

                    # A. Actual Inter-Rack Cycle Time (Measured at UNLOAD)
                    actual_cycle_time = 0.0
                    cycle_times = []
                    # We look at the sequence for UNLOAD station entries (where LoadID is steady)
                    # For simplicity, we can use the dip_df's Exit Time for the LAST station of each load
                    unload_stn = dip_df["Station No"].max()
                    last_stn_df = dip_df[
                        dip_df["Station No"] == unload_stn
                    ].sort_values("DipOut Time")
                    if len(last_stn_df) > 1:
                        u_times = last_stn_df["DipOut Time"].tolist()
                        cycle_times = [
                            u_times[i] - u_times[i - 1] for i in range(1, len(u_times))
                        ]
                        actual_cycle_time = sum(cycle_times) / len(cycle_times)
                    else:
                        actual_cycle_time = st.session_state.max_cycle_time

                    # B. Average Lead Time (Processing Time)
                    # Lead time = Exit from Unload - Entry into Load station
                    lead_times = []
                    for lid in dip_df["LoadID"].unique():
                        load_events = dip_df[dip_df["LoadID"] == lid]
                        if not load_events.empty:
                            lt = (
                                load_events["DipOut Time"].max()
                                - load_events["DipIn Time"].min()
                            )
                            lead_times.append(lt)
                    avg_lead_time = (
                        sum(lead_times) / len(lead_times) if lead_times else 0.0
                    )

                    # C. Target Cycle Time
                    # We can use the max Theoretical Bottleneck or the user-defined one
                    bottleneck_val = st.session_state.max_cycle_time

                    # D. Average Actual Dip (Time spent in tanks)
                    avg_actual_dip = dip_df["Actual Dip"].mean()

                    # --- 2. DISPLAY KPI ROW ---
                    kp3, kp4, kp5, kp6 = st.columns(4)
                    with kp3:
                        st.metric(
                            "Actual Cycle Time",
                            f"{actual_cycle_time:.1f}s",
                            help="The actual measured average cycle time from steady-state production.",
                        )
                    with kp4:
                        st.metric(
                            "Target Cycle Time",
                            f"{bottleneck_val:.1f}s",
                            help="The theoretical bottleneck cycle time.",
                        )
                    with kp5:
                        st.metric(
                            "Avg. Lead Time",
                            f"{avg_lead_time:.1f}s",
                            help="Average total processing time per load in steady state.",
                        )
                    with kp6:
                        # Throughput = 3600 / CycleTime
                        throughput = (
                            (3600 / actual_cycle_time) if actual_cycle_time > 0 else 0
                        )
                        st.metric("Throughput", f"{throughput:.1f} L/hr")

                    st.divider()

                    # --- NEW: Dip Time Uniformity Analysis Table ---
                    st.subheader("📐 Dip Time Uniformity Analysis")
                    if not dip_df.empty:
                        # Group by station to get aggregate stats
                        # First, handle the potential case where LoadID is not a simple count
                        # In dip_df, LoadID is the identifier (L1, L2...).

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

                        # Flatten multi-index columns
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
                                # Calculate dev from mean
                                dev = spread / 2
                                return f"X No (±{dev:.1f} s)"

                        uniform_df["Uniform?"] = uniform_df.apply(check_uniform, axis=1)

                        # Styling for uniformity table
                        def style_uniform(row):
                            if "X No" in str(row["Uniform?"]):
                                return [
                                    "background-color: #4a2b2b; color: #ff9999"
                                ] * len(row)
                            return [""] * len(row)

                        st.dataframe(
                            uniform_df.style.apply(style_uniform, axis=1),
                            use_container_width=True,
                            hide_index=True,
                        )

                    st.divider()

                    # Display the full dip time table with tolerance columns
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
                    # Filter to columns that exist in the result
                    display_cols = [c for c in display_cols if c in dip_df.columns]
                    st.dataframe(
                        dip_df[display_cols], use_container_width=True, hide_index=True
                    )

                    # Download Dip Log
                    csv_dip = dip_df.to_csv(index=False).encode("utf-8")
                    st.download_button(
                        label="📥 Download Dip Log (CSV)",
                        data=csv_dip,
                        file_name=f"dip_log_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                        mime="text/csv",
                    )

                    st.divider()

                    # Summary status KPI row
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

                    # NEW: Load Completion Table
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

                        # --- Bottleneck Insights Section ---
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
                                    # Identify the next bottleneck station
                                    next_p = tanks_list[stn_idx + 1].get("process_name")
                                    # Check if multiple tanks handle this process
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
                else:
                    st.info("Analytics data is currently empty.")
            else:
                st.info("No dip events detected in the current sequence.")
        except Exception as dip_err:
            st.error(f"Dip Analytics Error: {dip_err}")

        st.divider()

        # --- AI ACCURACY (Hiding as requested) ---
        # st.subheader("🤖 AI Training Accuracy")
        # epoch_csv = datafiles_path / "epoch_details.csv"
        # if epoch_csv.exists():
        #     accuracy_df = pd.read_csv(epoch_csv)
        #     if not accuracy_df.empty:
        #         last_row = accuracy_df.iloc[-1]
        #         acc_col1, acc_col2, acc_col3 = st.columns(3)
        #         with acc_col1:
        #             st.metric("Final Epoch Accuracy", last_row["Accuracy (%)"])
        #         with acc_col2:
        #             st.metric("Final Epoch Collisions", last_row["Collisions"])
        #         with acc_col3:
        #             st.metric("Final Reward", last_row["Total_Reward"])
        #
        #         # Plot accuracy
        #         accuracy_df["Acc_Float"] = pd.to_numeric(accuracy_df["Accuracy (%)"].str.replace("%", ""), errors="coerce")
        #         fig_acc = px.line(accuracy_df, x="Epoch", y="Acc_Float", title="PPO RL Agent Training Accuracy", markers=True)
        #         fig_acc.update_layout(yaxis_title="Accuracy (%)", xaxis_title="Epoch (Episode)")
        #         st.plotly_chart(fig_acc, use_container_width=True)
        #     else:
        #         st.info("Training records are empty.")
        # else:
        #     st.info("No AI training details found. Run training in generator to see accuracy.")

        st.divider()

        try:
            # --- WAGON UTILIZATION (Hiding as requested) ---
            # st.subheader("⚙️ Wagon Efficiency & Utilization")
            #
            # util_data = []
            # # Use original results to ensure we have all travel times
            # raw_results = st.session_state.results.copy()
            # raw_results["AccumulatedTime"] = pd.to_numeric(raw_results["AccumulatedTime"], errors="coerce")
            # raw_results["TravelTime"] = pd.to_numeric(raw_results["TravelTime"], errors="coerce")
            #
            # total_horizon = raw_results["AccumulatedTime"].max()
            #
            # if total_horizon and total_horizon > 0:
            #     u_col1, u_col2 = st.columns([2, 1])
            #     for wagon in sorted(raw_results["Wagon"].unique()):
            #         wagon_df = raw_results[raw_results["Wagon"] == wagon]
            #         # Busy time is the sum of TravelTime for non-WAIT commands
            #         # We ensure we are not including WAIT or empty strings
            #         busy_time = wagon_df[~wagon_df["Command"].str.upper().str.contains("WAIT", na=False)]["TravelTime"].sum()
            #         util_percent = min(100.0, (busy_time / total_horizon) * 100)
            #         util_data.append({
            #             "Wagon": f"Wagon {wagon}",
            #             "Utilization %": round(util_percent, 1),
            #             "Working Time (s)": round(busy_time, 1)
            #         })
            #
            #     if util_data:
            #         util_df = pd.DataFrame(util_data)
            #         with u_col1:
            #             fig_util = px.bar(
            #                 util_df,
            #                 x="Wagon",
            #                 y="Utilization %",
            #                 text_auto=".1f",
            #                 color="Wagon",
            #                 title=f"Wagon Utilization (Total Horizon: {total_horizon:.1f}s)",
            #                 range_y=[0, 105]
            #             )
            #             st.plotly_chart(fig_util, use_container_width=True)
            #
            #         with u_col2:
            #             st.dataframe(util_df, use_container_width=True, hide_index=True)
            #     else:
            #         st.warning("No utilization data could be calculated from the sequence.")
            # else:
            #     st.info("Waiting for simulation results to calculate utilization...")

            # --- 2. Cycle Time per Load Pair (Bar Chart) ---
            st.subheader("⏱️ Cycle Time per Load Pair")
            if len(cycle_times) > 0:
                pair_labels = [f"L{i}→L{i + 1}" for i in range(1, len(cycle_times) + 1)]
                ct_df = pd.DataFrame(
                    {"Load Pair": pair_labels, "Cycle Time (s)": cycle_times}
                )

                fig_ct = px.bar(
                    ct_df,
                    x="Load Pair",
                    y="Cycle Time (s)",
                    title="Inter-Rack Cycle Time at Unload Station",
                    text_auto=".1f",
                )
                fig_ct.add_hline(
                    y=bottleneck_val,
                    line_dash="dash",
                    line_color="red",
                    annotation_text="Target Cycle Time",
                )
                st.plotly_chart(fig_ct, use_container_width=True)

            # --- 4. Way-Time Line Diagram (Load × Station) ---
            st.subheader("🌊 Way-Time Diagram (Load x Station)")

            if not dip_df.empty:
                # Filter to steady-state loads for cleaner visual if needed
                # (dip_df is already filtered by show_steady_only earlier in the code)

                fig_way_load = go.Figure()

                # Assign a color per load
                unique_loads = sorted(dip_df["LoadID"].unique())
                colors = px.colors.qualitative.Plotly
                load_to_color = {
                    lid: colors[i % len(colors)] for i, lid in enumerate(unique_loads)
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
                            # Add thick line marker for better visibility as in screenshot
                            fig_way_load.add_trace(
                                go.Scatter(
                                    x=[start_t, end_t],
                                    y=[stn_name, stn_name],
                                    mode="lines",
                                    line=dict(
                                        color=load_to_color[lid], width=15
                                    ),  # Thicker bars
                                    name=f"Load {lid}",
                                    legendgroup=f"Load {lid}",
                                    showlegend=False,
                                )
                            )

                # Add one legend item per load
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

            # --- 5. Way-Time Diagram (Wagon Position vs. Time) (Hiding as requested) ---
            # st.subheader("🏗️ Way-Time Diagram (Wagon Movement)")
            # fig_way_wagon = go.Figure()
            # for w in df["Wagon"].unique():
            #     w_df = df[df["Wagon"] == w].copy()
            #     w_df["Value_Numeric"] = pd.to_numeric(w_df["Value"], errors="coerce")
            #     w_df = w_df.dropna(subset=["Value_Numeric"])
            #
            #     stn_dist = {float(t.get("station_no", 0)): float(t.get("distance_mm", 0)) for t in tanks_list}
            #     w_df["Distance_mm"] = w_df["Value_Numeric"].map(stn_dist)
            #     w_df = w_df.sort_values("AccumulatedTime")
            #
            #     prev_time = w_df["AccumulatedTime"].iloc[0] if not w_df.empty else 0.0
            #     prev_dist = w_df["Distance_mm"].iloc[0] if not w_df.empty else 0.0
            #
            #     for _, row in w_df.iterrows():
            #         curr_time = float(row["AccumulatedTime"])
            #         curr_dist = row["Distance_mm"]
            #         cmd = str(row["Command"]).upper()
            #
            #         if "WAIT" in cmd or "SET INT" in cmd:
            #             fig_way_wagon.add_trace(go.Scatter(
            #                 x=[prev_time, curr_time], y=[prev_dist, curr_dist],
            #                 mode='lines', line=dict(color='red', width=2),
            #                 showlegend=False, name=f"{w} Wait", legendgroup=f"{w}_wait"
            #             ))
            #         elif "MOVE TO" in cmd or "RETURN" in cmd:
            #             fig_way_wagon.add_trace(go.Scatter(
            #                 x=[prev_time, curr_time], y=[prev_dist, curr_dist],
            #                 mode='lines', line=dict(color='lightblue', width=2, dash='dot'),
            #                 showlegend=False, name=f"{w} Empty", legendgroup=f"{w}_empty"
            #             ))
            #         else:
            #             fig_way_wagon.add_trace(go.Scatter(
            #                 x=[prev_time, curr_time], y=[prev_dist, curr_dist],
            #                 mode='lines', line=dict(color='blue', width=2),
            #                 showlegend=False, name=f"{w} Loaded", legendgroup=f"{w}_loaded"
            #             ))
            #
            #         prev_time = curr_time
            #         prev_dist = curr_dist
            #
            #     # Dummy traces for legend
            #     fig_way_wagon.add_trace(go.Scatter(x=[None], y=[None], mode='lines', line=dict(color='blue'), name=f"{w} Loaded", legendgroup=f"{w}_loaded"))
            #     fig_way_wagon.add_trace(go.Scatter(x=[None], y=[None], mode='lines', line=dict(color='lightblue', dash='dot'), name=f"{w} Empty", legendgroup=f"{w}_empty"))
            #     fig_way_wagon.add_trace(go.Scatter(x=[None], y=[None], mode='lines', line=dict(color='red'), name=f"{w} Wait", legendgroup=f"{w}_wait"))
            #
            # fig_way_wagon.update_layout(title="Wagon Way-Time Diagram", xaxis_title="Time (s)", yaxis_title="Distance (mm)", height=600)
            # st.plotly_chart(fig_way_wagon, use_container_width=True)

            # STEP CHART (Enhanced Stacked View) (Hiding as requested)
            # st.subheader("📈 Wagon Execution Path (Stacked View)")
            #
            # df["Value_Numeric"] = pd.to_numeric(df["Value"], errors="coerce")
            # plot_df = df.dropna(subset=["Value_Numeric"]).copy()
            #
            # # --- PREPARE LABELS (Matching reference style) ---
            # def get_action_label(row):
            #     t = f"{float(row['AccumulatedTime']):.1f}"
            #     cmd = str(row['Command']).upper()
            #     if "GET" in cmd or "LOAD" in cmd:
            #         return f"{t}<br>↑"  # Up arrow for Lift
            #     elif "PUT" in cmd or "UNLOAD" in cmd:
            #         return f"{t}<br>↓"  # Down arrow for Drop
            #     elif "RETURN" in cmd:
            #         return "🏠"
            #     else:
            #         return ""
            #
            # plot_df["ActionLabel"] = plot_df.apply(get_action_label, axis=1)
            #
            # # Calculate dynamic height: ~180px per wagon lane
            # unique_wagons = sorted(plot_df["Wagon"].unique(), reverse=True) # Top to bottom
            # chart_height = 200 + (len(unique_wagons) * 160)
            #
            # fig2 = px.line(
            #     plot_df,
            #     x="AccumulatedTime",
            #     y="Value_Numeric",
            #     color="Wagon",
            #     facet_row="Wagon",  # CREATE THE STACKED LANES
            #     markers=True,
            #     line_shape="hv",
            #     text="ActionLabel",
            #     labels={"Value_Numeric": "Station", "AccumulatedTime": "Time (s)"},
            #     title="Wagon Action Timeline (Individual Wagon Lanes)",
            #     category_orders={"Wagon": unique_wagons}, # Ensure consistent stacking
            #     height=chart_height,
            # )
            #
            # # Formatting to match high-end industrial dark mode
            # fig2.update_traces(
            #     textposition="top center",
            #     textfont_size=11, # Increased for dark mode
            #     textfont_color="#cccccc",
            #     marker=dict(size=9, line=dict(width=1, color='#1e3c72'))
            # )
            #
            # # Ensure each lane is independent and clean with dark styles
            # fig2.update_yaxes(
            #     matches=None,
            #     showgrid=True,
            #     tickmode="linear",
            #     dtick=5,
            #     zeroline=False,
            #     gridcolor="#333", # Darker grid
            #     tickfont=dict(color="#888")
            # )
            #
            # fig2.update_xaxes(
            #     showgrid=True,
            #     gridcolor="#333", # Darker grid
            #     tickfont=dict(color="#888"),
            #     rangeslider=dict(visible=False) # REMOVE REDUNDANT RANGE SLIDER (Double display)
            # )
            #
            # # Remove "Wagon=" prefix from facet labels and style them for dark mode
            # fig2.for_each_annotation(lambda a: a.update(
            #     text=f"<b>{a.text.split('=')[-1]}</b>",
            #     font=dict(size=14, color="#ffffff") # White labels
            # ))
            #
            # # --- EXPAND X-AXIS FOR CLARITY ---
            # max_time = plot_df["AccumulatedTime"].max()
            # dynamic_width = max(1200, int(max_time * 2.5))
            #
            # fig2.update_layout(
            #     width=dynamic_width,
            #     margin=dict(l=60, r=40, t=60, b=60),
            #     plot_bgcolor="#0e1117", # Dark Background
            #     paper_bgcolor="#0e1117", # Dark Background
            #     font=dict(color="white"),
            #     hovermode="x unified",
            #     showlegend=True,
            #     legend=dict(
            #         orientation="h",
            #         yanchor="bottom",
            #         y=1.02,
            #         xanchor="right",
            #         x=1,
            #         bgcolor="rgba(0,0,0,0)",
            #         font=dict(color="white")
            #     )
            # )
            #
            # # Enable horizontal scrolling in Streamlit with Dark Theme Wrapper
            # st.markdown(
            #     f'''
            #     <div style="overflow-x: auto; white-space: nowrap; border: 1px solid #333; border-radius: 8px; padding: 10px; background: #0e1117; margin-top: 10px;">
            #     ''',
            #     unsafe_allow_html=True
            # )
            # st.plotly_chart(fig2, use_container_width=False, config={'displayModeBar': True})
            # st.markdown('</div>', unsafe_allow_html=True)

            # --- EXPORT TO EXCEL BUTTON ---
            st.divider()
            st.subheader("📥 Export Final Report")

            # Prepare all DataFrames for export
            export_dfs = {
                "1. Sequence": df.copy(),
                "2. Dip Log (Variance)": dip_df.copy() if not dip_df.empty else None,
            }

            if "stats_rows" in locals() and stats_rows:
                export_dfs["3. FB Cycle Summary"] = pd.DataFrame(stats_rows)

            if "cycle_times" in locals() and cycle_times:
                export_dfs["4. Cycle Time per Pair"] = pd.DataFrame(
                    {
                        "Load Pair": [
                            f"L{i}→L{i + 1}" for i in range(1, len(cycle_times) + 1)
                        ],
                        "Cycle Time (s)": cycle_times,
                    }
                )

            # 6. Way-Time Diagram (Load x Station) - Tabular version
            if not dip_df.empty:
                way_time_table = dip_df[
                    [
                        "LoadID",
                        "Station No",
                        "Station Name",
                        "DipIn Time",
                        "DipOut Time",
                        "Actual Dip",
                    ]
                ].copy()
                export_dfs["5. Way-Time Data"] = way_time_table

            excel_data = to_excel(export_dfs)

            st.download_button(
                label="📥 DOWNLOAD COMPREHENSIVE EXCEL REPORT",
                data=excel_data,
                file_name=f"Protovec_Analysis_Report_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
                type="primary",
            )

        except Exception as vis_err:
            st.error(f"Visualization Error: {vis_err}")

# --- TAB 4: SAVED CONFIGS (MongoDB) ---
with tab4:
    st.markdown("### ☁️ Saved Configurations — TankFlowAi DB")

    if not MONGO_AVAILABLE:
        st.error("❌ `mongo_db.py` module not found. Cannot connect to MongoDB.")
    else:
        # ── Connection Status ──────────────────────────────────────────────
        list_result = mongo_db.list_configs()
        if not list_result["ok"]:
            st.error(list_result["error"])
            st.info(
                "🛠️ **Setup instructions:**\n\n"
                "1. Download MongoDB Community Edition → https://www.mongodb.com/try/download/community\n"
                "2. Install with default settings (runs as a Windows service automatically)\n"
                "3. Restart this app — the **TankFlowAi** database will be created automatically."
            )
        else:
            configs = list_result["configs"]

            col_list, col_actions = st.columns([2, 1])

            with col_list:
                st.markdown(f"**{len(configs)} configuration(s) in TankFlowAi DB:**")
                if not configs:
                    st.info(
                        "No configurations saved yet. Generate a sequence to save one."
                    )
                else:
                    cfg_table = [
                        {
                            "Config Name": c["config_name"],
                            "Saved At (UTC)": c.get("saved_at", "")[:19].replace(
                                "T", " "
                            ),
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

                # ── Load Config ────────────────────────────────────────────
                if st.button(
                    "📂 LOAD CONFIG",
                    use_container_width=True,
                    disabled=not bool(config_names),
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
                            f"✅ Loaded **'{selected_cfg}'** — go to Configuration tab to review data."
                        )
                        st.rerun()
                    else:
                        st.error(load_result["error"])

                # ── Delete Config ──────────────────────────────────────────
                if st.button(
                    "🗑️ DELETE CONFIG",
                    use_container_width=True,
                    disabled=not bool(config_names),
                ):
                    del_result = mongo_db.delete_config(selected_cfg)
                    if del_result["ok"]:
                        st.success(
                            f"🗑️ Deleted **'{selected_cfg}'** from TankFlowAi DB."
                        )
                        st.rerun()
                    else:
                        st.error(del_result["error"])

            st.divider()

            # ── Preview selected config's collections ──────────────────────
            if config_names:
                with st.expander(f"🔍 Preview data for: {selected_cfg}"):
                    prev_result = mongo_db.load_config(selected_cfg)
                    if prev_result["ok"]:
                        ptab1, ptab2, ptab3, ptab4, ptab5 = st.tabs(
                            [
                                "stationMaster",
                                "wagonMaster",
                                "CrosstrollyMaster",
                                "SequnceMaster",
                                "dipTimeMaster",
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

# ==========================================
# FOOTER
# ==========================================
st.markdown("---")
st.markdown(
    "<div style='text-align: center; color: gray;'>"
    "Protovec v16.0 | Advanced Industrial Automation Tool | © 2026"
    "</div>",
    unsafe_allow_html=True,
)
