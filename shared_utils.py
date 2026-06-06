import streamlit as st
import pandas as pd
import os
import sys
import io
from pathlib import Path
from datetime import datetime, timedelta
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
        "Could not find VAdvanced16.py in the folder. Please ensure the directory structure is correct."
    )
    st.info("Current Directory: " + os.getcwd())
    st.stop()

# Import MongoDB helper
try:
    import mongo_db

    MONGO_AVAILABLE = True
except ImportError:
    MONGO_AVAILABLE = False


def to_excel(dfs_dict):
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        for sheet_name, df in dfs_dict.items():
            if df is not None:
                clean_name = "".join(
                    [c for c in sheet_name if c.isalnum() or c in " _"]
                )[:31]
                title_df = pd.DataFrame(
                    [
                        [f"REPORT: {sheet_name}"],
                        [f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"],
                        [""],
                    ]
                )
                title_df.to_excel(
                    writer, index=False, header=False, sheet_name=clean_name, startrow=0
                )
                df.to_excel(writer, index=False, sheet_name=clean_name, startrow=4)
                worksheet = writer.sheets[clean_name]
                for idx, col in enumerate(df.columns):
                    series = df[col]
                    max_len = max(series.astype(str).map(len).max(), len(str(col))) + 2
                    col_letter = get_column_letter(idx + 1)
                    worksheet.column_dimensions[col_letter].width = min(max_len, 50)
    return output.getvalue()


def standardize_wagon_df(df: pd.DataFrame) -> pd.DataFrame:
    rename_map = {
        "transporter name": "Wagon_No",
        "row": "Row_Number",
        "superfast speedmtrs/min": "Superfast_Speed",
        "fast speed mtrs/min": "Fast_Speed",
        "slow speed mtrs/min": "Slow_Speed",
        "lift time seconds": "Lift_Time",
        "lower time seconds": "Lower_Time",
        "minimum station no": "Minimum_Station_No",
        "maximum station no": "Maximum_Station_No",
        "basic position": "Basic_Position",
        "wagon length (mm)": "Wagon_Length (mm)",
        "wagon_no": "Wagon_No",
        "row_number": "Row_Number",
        "superfast_speed": "Superfast_Speed",
        "fast_speed": "Fast_Speed",
        "slow_speed": "Slow_Speed",
        "lift_time": "Lift_Time",
        "lower_time": "Lower_Time",
        "minimum_station_no": "Minimum_Station_No",
        "maximum_station_no": "Maximum_Station_No",
        "basic_position": "Basic_Position",
        "wagon_length": "Wagon_Length (mm)",
        "safety_buffer (mm)": "Safety_Buffer (mm)",
        "size factor": "Size Factor",
        "size_factor": "Size Factor",
        "station_occupy_factor": "Station_Occupy_Factor",
        "station occupy factor": "Station_Occupy_Factor",
    }
    df_clean = df.copy()
    cleaned_cols = {col: str(col).lower().strip() for col in df_clean.columns}

    new_cols = []
    for col in df_clean.columns:
        clean_key = cleaned_cols[col]
        if clean_key in rename_map:
            new_cols.append(rename_map[clean_key])
        else:
            new_cols.append(col)
    df_clean.columns = new_cols

    required_cols = [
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
    for rcol in required_cols:
        if rcol not in df_clean.columns:
            if rcol == "Plant_ID":
                df_clean[rcol] = 1
            elif rcol in ["Size Factor", "Station_Occupy_Factor"]:
                df_clean[rcol] = 1.0
            elif rcol in ["Safety_Buffer (mm)"]:
                df_clean[rcol] = 0.0
            else:
                df_clean[rcol] = 0.0

    if "Wagon_No" in df_clean.columns:

        def clean_wagon_no(val):
            if isinstance(val, str):
                import re

                nums = re.findall(r"\d+", val)
                if nums:
                    return int(nums[0])
            try:
                return int(float(val))
            except:
                return val

        df_clean["Wagon_No"] = df_clean["Wagon_No"].apply(clean_wagon_no)

    return df_clean[required_cols]


def standardize_tanks_df(df: pd.DataFrame) -> pd.DataFrame:
    rename_map = {
        "project_id": "project_id",
        "station_no": "station_no",
        "process_name": "process_name",
        "criticality": "critical_status",
        "critical_status": "critical_status",
        "distance_mm": "distance_mm",
        "dip_time_sec": "dip_time_sec",
        "min_dip_time_sec": "min_dip_time_sec",
        "max_dip_time_sec": "max_dip_time_sec",
        "row": "Row",
        "station_type": "station_type",
    }
    df_clean = df.copy()
    cleaned_cols = {col: str(col).lower().strip() for col in df_clean.columns}

    new_cols = []
    for col in df_clean.columns:
        clean_key = cleaned_cols[col]
        if clean_key in rename_map:
            new_cols.append(rename_map[clean_key])
        else:
            new_cols.append(col)
    df_clean.columns = new_cols

    required_cols = [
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
    for rcol in required_cols:
        if rcol not in df_clean.columns:
            if rcol == "project_id":
                df_clean[rcol] = "SMRT"
            elif rcol == "critical_status":
                df_clean[rcol] = "LOW"
            elif rcol == "station_type":
                df_clean[rcol] = "TANK"
            elif rcol == "min_dip_time_sec":
                df_clean[rcol] = df_clean.get("dip_time_sec", 0.0)
            elif rcol == "max_dip_time_sec":
                df_clean[rcol] = df_clean.get("dip_time_sec", 0.0)
            else:
                df_clean[rcol] = 0.0

    return df_clean[required_cols]


def standardize_ct_df(df: pd.DataFrame) -> pd.DataFrame:
    rename_map = {
        "id": "ID",
        "plant_id": "Plant_ID",
        "crosstrolly_number": "CrossTrolleyNo",
        "crosstrolley_no": "CrossTrolleyNo",
        "crosstrolleyval": "CrossTrolleyNo",
        "crosstrolley no": "CrossTrolleyNo",
        "source_row_station_no": "Row1StationNo",
        "row1stationno": "Row1StationNo",
        "destination_row_station_no": "Row2StationNo",
        "row2stationno": "Row2StationNo",
        "speed": "Speed",
    }
    df_clean = df.copy()
    cleaned_cols = {col: str(col).lower().strip() for col in df_clean.columns}

    new_cols = []
    for col in df_clean.columns:
        clean_key = cleaned_cols[col]
        if clean_key in rename_map:
            new_cols.append(rename_map[clean_key])
        else:
            new_cols.append(col)
    df_clean.columns = new_cols

    required_cols = [
        "ID",
        "Plant_ID",
        "CrossTrolleyNo",
        "Row1StationNo",
        "Row2StationNo",
        "Speed",
    ]
    for rcol in required_cols:
        if rcol not in df_clean.columns:
            if rcol == "Plant_ID":
                df_clean[rcol] = 1
            elif rcol == "ID":
                df_clean[rcol] = range(1, len(df_clean) + 1)
            else:
                df_clean[rcol] = 0.0

    return df_clean[required_cols]


SESSION_DURATION = 900


def check_session_timeout():
    if not st.session_state.get("authenticated") or not st.session_state.get("user"):
        return
    now = datetime.now()
    last_activity = st.session_state.get("last_activity")
    if last_activity is None:
        st.session_state.last_activity = now
        return
    if isinstance(last_activity, str):
        last_activity = datetime.fromisoformat(last_activity)
    elapsed = (now - last_activity).total_seconds()
    if elapsed > SESSION_DURATION:
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.session_state.authenticated = False
        st.session_state.user = None
        st.session_state.form_error = "Session expired. Please sign in again."
        st.switch_page("pages/01_Sign_In.py")
        st.stop()
    st.session_state.last_activity = now


def get_session_remaining():
    last_activity = st.session_state.get("last_activity")
    if last_activity is None:
        return "N/A"
    if isinstance(last_activity, str):
        last_activity = datetime.fromisoformat(last_activity)
    elapsed = (datetime.now() - last_activity).total_seconds()
    remaining = max(0, SESSION_DURATION - elapsed)
    mins = int(remaining // 60)
    secs = int(remaining % 60)
    return f"{mins:02d}:{secs:02d}"


def init_session_state():
    datafiles_path = Path(__file__).parent

    if "wagon_df" not in st.session_state:
        wagon_csv = datafiles_path / "wagon_config.csv"
        if wagon_csv.exists():
            try:
                raw_df = pd.read_csv(wagon_csv)
                st.session_state.wagon_df = standardize_wagon_df(raw_df)
            except Exception:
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
        else:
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
        tanks_csv = datafiles_path / "tanks_csv.csv"
        cache_tanks = datafiles_path / "_cache_tanks.csv"
        if tanks_csv.exists():
            try:
                raw_df = pd.read_csv(tanks_csv)
                st.session_state.tanks_df = standardize_tanks_df(raw_df)
            except Exception:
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
        elif cache_tanks.exists():
            try:
                st.session_state.tanks_df = pd.read_csv(cache_tanks)
            except Exception:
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
        else:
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
        ct_csv = datafiles_path / "CrosstrollyMaster.csv"
        if ct_csv.exists():
            try:
                raw_df = pd.read_csv(ct_csv)
                st.session_state.crosstrolly_df = standardize_ct_df(raw_df)
            except Exception:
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
        else:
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
        cache_file = datafiles_path / "_cache_results.csv"
        if cache_file.exists():
            try:
                df = pd.read_csv(cache_file)
                if "LoadID" in df.columns:
                    df["LoadID"] = df["LoadID"].apply(
                        lambda x: (
                            str(int(float(x)))
                            if pd.notna(x) and str(x).strip() != ""
                            else ""
                        )
                    )
                st.session_state.results = df
            except Exception:
                st.session_state.results = None
        else:
            st.session_state.results = None

    if "max_cycle_time" not in st.session_state:
        meta_file = datafiles_path / "_cache_meta.txt"
        if meta_file.exists():
            try:
                st.session_state.max_cycle_time = float(meta_file.read_text().strip())
            except Exception:
                st.session_state.max_cycle_time = 324.0
        else:
            st.session_state.max_cycle_time = 324.0

    if "ct_time" not in st.session_state:
        st.session_state.ct_time = 25.0


def inject_custom_styling():
    st.markdown(
        """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }
    
    /* Core Layout Redefinition */
    .stApp {
        background-image: radial-gradient(circle at 50% 0%, #1e293b 0%, #0f172a 100%) !important;
        background-color: #0f172a !important;
    }
    
    /* Step Banners to group card steps beautifully */
    .step-banner {
        background: linear-gradient(135deg, rgba(30, 41, 59, 0.75) 0%, rgba(15, 23, 42, 0.9) 100%);
        border: 1px solid rgba(255, 255, 255, 0.05);
        border-left: 4px solid #3b82f6;
        padding: 1rem 1.5rem;
        border-radius: 10px;
        margin: 2rem 0 1.2rem 0;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15);
    }
    .step-banner h3 {
        margin: 0 !important;
        font-size: 1.2rem !important;
        font-weight: 700 !important;
        color: #ffffff !important;
        display: flex !important;
        align-items: center !important;
        gap: 0.6rem !important;
    }
    
    /* Premium Metric Box redone */
    div[data-testid="stMetric"] {
        background-color: #1e293b !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 12px !important;
        padding: 1.1rem !important;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.18) !important;
        transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
    }
    div[data-testid="stMetric"]:hover {
        transform: translateY(-2px) !important;
        border-color: rgba(59, 130, 246, 0.4) !important;
        box-shadow: 0 6px 20px rgba(59, 130, 246, 0.15) !important;
    }
    div[data-testid="stMetric"] label {
        color: #94a3b8 !important;
        font-weight: 600 !important;
        font-size: 0.8rem !important;
        letter-spacing: 0.8px !important;
        text-transform: uppercase !important;
        margin-bottom: 4px !important;
    }
    div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
        color: #ffffff !important;
        font-weight: 800 !important;
        font-size: 1.8rem !important;
        background: linear-gradient(135deg, #ffffff 0%, #cbd5e1 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    
    /* Segmented Control Tabs styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #1e293b !important;
        padding: 6px !important;
        border-radius: 12px !important;
        border: 1px solid rgba(255, 255, 255, 0.06) !important;
    }
    .stTabs [data-baseweb="tab"] {
        height: 40px !important;
        background-color: transparent !important;
        border: none !important;
        color: #94a3b8 !important;
        font-weight: 600 !important;
        font-size: 0.9rem !important;
        border-radius: 8px !important;
        padding: 0 1.2rem !important;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
    }
    .stTabs [aria-selected="true"] {
        background-color: #3b82f6 !important;
        color: #ffffff !important;
        box-shadow: 0 4px 12px rgba(59, 130, 246, 0.25) !important;
    }
    
    /* Buttons Custom Layout */
    div.stButton > button {
        border-radius: 10px !important;
        font-weight: 600 !important;
        padding: 0.55rem 1.8rem !important;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
    }
    /* Primary buttons */
    div.stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #3b82f6 0%, #1d4ed8 100%) !important;
        color: #ffffff !important;
        border: none !important;
        box-shadow: 0 4px 14px rgba(59, 130, 246, 0.3) !important;
    }
    div.stButton > button[kind="primary"]:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 6px 20px rgba(59, 130, 246, 0.45) !important;
    }
    /* Secondary buttons */
    div.stButton > button[kind="secondary"] {
        background: rgba(255, 255, 255, 0.03) !important;
        color: #f1f5f9 !important;
        border: 1px solid rgba(255, 255, 255, 0.12) !important;
    }
    div.stButton > button[kind="secondary"]:hover {
        background: rgba(255, 255, 255, 0.08) !important;
        border-color: #3b82f6 !important;
        color: #ffffff !important;
        transform: translateY(-1px) !important;
    }
    
    /* Standard Input Styling */
    div[data-testid="stTextInput"] input, div[data-testid="stNumberInput"] input, div[data-testid="stTextArea"] textarea {
        background-color: #1e293b !important;
        border: 1.5px solid rgba(255, 255, 255, 0.1) !important;
        border-radius: 10px !important;
        color: #f1f5f9 !important;
        font-size: 0.92rem !important;
        padding: 10px 14px !important;
        transition: all 0.2s ease !important;
    }
    div[data-testid="stTextInput"] input:focus, div[data-testid="stNumberInput"] input:focus {
        border-color: #3b82f6 !important;
        box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.15) !important;
    }
    
    /* File uploader box */
    div[data-testid="stFileUploader"] {
        border: 1.5px dashed rgba(255, 255, 255, 0.15) !important;
        background-color: rgba(30, 41, 59, 0.4) !important;
        border-radius: 10px !important;
        padding: 1.2rem !important;
        transition: all 0.2s ease !important;
    }
    div[data-testid="stFileUploader"]:hover {
        border-color: #3b82f6 !important;
        background-color: rgba(30, 41, 59, 0.7) !important;
    }
    
    /* DataFrame alignments & table styles */
    [data-testid="stDataFrame"] div, [data-testid="stDataFrame"] span {
        text-align: center !important;
        justify-content: center !important;
    }
    div[data-testid="stDataEditor"] div, div[data-testid="stDataEditor"] span {
        text-align: center !important;
        justify-content: center !important;
    }
    .glideDataEditor-container div { text-align: center !important; }
</style>
""",
        unsafe_allow_html=True,
    )


def render_footer():
    st.markdown("---")
    st.markdown(
        "<div style='text-align: center; color: gray;'>"
        "Protovec v16.0 | Advanced Industrial Automation Tool | © 2026"
        "</div>",
        unsafe_allow_html=True,
    )
