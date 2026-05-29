# TankFlowAi — Project Technical Report

> **Project:** TankFlowAi Advanced Industrial Scheduler  
> **Engine Version:** VAdvanced16  
> **Platform:** Python / Streamlit  
> **Database:** MongoDB (local, `TankFlowAi`)  
> **Prepared for:** Project Report Submission

---

## Table of Contents

1. [System Overview](#1-system-overview)
2. [Architecture](#2-architecture)
3. [Scheduling Algorithm (VAdvanced16)](#3-scheduling-algorithm-vadvanced16)
4. [Analytics Engine](#4-analytics-engine)
5. [MongoDB Database Structure](#5-mongodb-database-structure)
6. [Role-Based Access Control (RBAC)](#6-role-based-access-control-rbac)
7. [Data Flow Diagram](#7-data-flow-diagram)
8. [Glossary](#8-glossary)

---

## 1. System Overview

TankFlowAi is a physics-based industrial automation scheduling system designed for multi-station electroplating and surface treatment plants. The system simulates the movement of material carriers (called **Wagons** or **Hoists**) across a linear array of chemical process tanks, ensuring:

- Every load spends the correct amount of time in each chemical bath (dip time compliance).
- Wagons never collide with each other.
- Throughput (loads per hour) is maximised by minimising carrier wait times.
- High-criticality stations (where over-processing causes part rejection) are protected by strict deadline enforcement.

The output is a **deterministic PLC-ready step sequence** of `GET FROM` / `PUT ON` / `WAIT FOR SEC` instructions that can be downloaded as CSV or Excel for integration into plant control systems.

---

## 2. Architecture

```
┌──────────────────────────────────────────────────────────┐
│                   Streamlit Web UI (index.py)            │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌─────────┐  │
│  │ Config   │  │Execution │  │ Analysis │  │ Saved   │  │
│  │  Tab     │  │  Tab     │  │  Tab     │  │ Configs │  │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬────┘  │
└───────┼─────────────┼─────────────┼──────────────┼───────┘
        │             │             │              │
        ▼             ▼             ▼              ▼
┌──────────────────────────────────────────────────────────┐
│               shared_utils.py (Helper Layer)             │
│  • init_session_state()   • inject_custom_styling()      │
│  • standardize_wagon_df() • standardize_tanks_df()       │
│  • standardize_ct_df()    • to_excel()  • render_footer()│
└──────────────────────────┬───────────────────────────────┘
                           │
              ┌────────────┴────────────┐
              ▼                         ▼
  ┌───────────────────┐     ┌──────────────────────┐
  │  VAdvanced16.py   │     │     mongo_db.py       │
  │ (Scheduling &     │     │  (MongoDB CRUD Layer) │
  │  Analytics Engine)│     │  save_all()           │
  │                   │     │  load_config()        │
  │  generate_seq()   │     │  list_configs()       │
  │  calc_dip_times() │     │  delete_config()      │
  └───────────────────┘     └──────────┬───────────┘
                                        │
                             ┌──────────▼──────────┐
                             │  MongoDB (Local)     │
                             │  Database: TankFlowAi│
                             │  5 Collections       │
                             └─────────────────────┘
```

---

## 3. Scheduling Algorithm (VAdvanced16)

The core engine is implemented in [`VAdvanced16.py`](file:///d:/DOWNLODEEE/New%20folder/New%20folder/VAdvanced16.py) and operates as a **heuristic simulation** with **greedy priority-based dispatching** and **deadline violation scoring**.

### 3.1 Input Parameters

| Parameter | Type | Description |
|---|---|---|
| `tanks_data` | List of dicts | All station records from `stationMaster` |
| `config` | Dict of dicts | Wagon speed/timing configuration from `wagonMaster` |
| `num_loads` | Integer | Number of real production loads to simulate |
| `n_flightbars` | Integer | Number of physical load carriers available |
| `verbose` | Boolean | Enable debug output |

### 3.2 Phase 1 — Station Indexing

The algorithm begins by reading `tanks_data` and building an internal `stations` dictionary keyed by `station_no`. For each station the following properties are extracted:

- `name` — process name (e.g. "ZINC PHOSPHATING")
- `dist` — absolute linear distance in mm from a reference point
- `dip` — target dip time in seconds
- `max_dip` — maximum permissible dip time (deadline), `∞` if unrestricted
- `stype` — `LOAD`, `UNLOAD`, or `TANK`
- `active` — whether the station participates in the sequence (`Process_NO` must be set)
- `can_rest` — whether a load carrier can pause here while waiting

The list of active stations (`active_snos`) defines the **process path** — the ordered route every load must traverse from `LOAD_SNO` to `UNLOAD_SNO`.

### 3.3 Phase 2 — Wagon Speed Extraction

From the `config` dictionary the engine reads:

```
FAST_SPD  = Fast_Speed (m/min) × 1000 / 60    → mm/s (travel with load)
SUPER_SPD = Superfast_Speed (m/min) × 1000 / 60 → mm/s (return empty)
LIFT_T    = Lift_Time (seconds)
LOWER_T   = Lower_Time (seconds)
```

The travel time between any two stations is computed as:

```
travel_t(A, B, loaded) = |dist(B) − dist(A)| / speed + LIFT_T + LOWER_T
```

Where `speed = FAST_SPD` when carrying a load and `SUPER_SPD` when returning empty.

### 3.4 Phase 3 — Parallel Tank (Load Balancing) Analysis

When multiple stations share the same `Process_NO` (e.g. two ZINC PHOSPHATING tanks), the engine identifies them as **alternative tanks** (`alt_tanks`). It then calculates:

**Reference Cycle Time per Process Group:**

```
T_ref = dip_time_of_group + max(travel_time_to_next_station)
```

The **uniform dip** for each alternative tank is back-calculated so that all tanks in the group deliver loads to the next station at exactly `T_ref` intervals — ensuring equal load distribution (load balancing).

**Effective Ready Dip** is then defined as:

```
effective_ready_dip(sno) = min(uniform_dip(sno), max_dip(sno))
```

This ensures a load is never held past its deadline even if the ideal dip hasn't completed.

### 3.5 Phase 4 — Bottleneck Cycle Time Estimation

Before simulation begins, the theoretical minimum cycle time is estimated per station:

```
For single stations:   bottleneck = dip_time + travel_to_next
For alt-tank groups:   bottleneck = T_ref / number_of_tanks_in_group
```

```
target_cycle_time = max(all bottleneck values)
```

This value represents the **maximum achievable throughput** and is later compared against the measured actual cycle time in analytics.

### 3.6 Phase 5 — Simulation Loop

The simulation uses a **discrete-event driven clock** (`clock`) with up to `100,000` iterations. Each iteration selects the single best action from two candidate categories:

#### 3.6.1 Candidate A — Best Loaded Move

For each tank currently holding a load, the scheduler evaluates moving that load to its next destination:

1. **Arrival time** at pickup station: `arrive = clock + travel_t(wagon_pos, sno)`
2. **Load ready time**: `ready = entry_time + effective_ready_dip(sno)`
3. **Pickup time**: `pickup = max(arrive, ready)`
4. **Delivery time**: `end_t = pickup + travel_t(sno, dest)`

**Deadline Violation Scoring:**  
For every other occupied station in the plant, if the proposed move would prevent the wagon from reaching that station before its `max_dip` deadline, a penalty is added:

```
violations += 1000   (if end_t + travel_to_other > other.deadline)
violations += 500    (if chain_free_t > other.deadline)   ← look-ahead
```

The `score` for each candidate is `(violations, pickup_time)`. The candidate with the **lowest score** (fewest violations, then earliest pickup) wins.

#### 3.6.2 Candidate B — Best Empty Return

For each carrier sitting empty at an unload station, the scheduler evaluates returning it to the load station:

```
arrive = clock + travel_t(wagon_pos, empty_sno)
end_t  = arrive + travel_t(empty_sno, LOAD_SNO)
```

Deadline violations are scored identically. The best-scored empty return is selected as Candidate B.

#### 3.6.3 Action Selection

The algorithm prefers **Candidate A (loaded move)** unless:
- No loaded move is possible (all destinations blocked), **OR**
- The load station is stalled (no carriers available) and Candidate B scores better.

When a **loaded move** is executed:
1. A `WAIT FOR SEC` instruction is emitted if `wait > 0.1s`
2. A `GET FROM` instruction is emitted with wagon travel time
3. A `PUT ON` instruction is emitted with load travel time
4. If the destination is `UNLOAD_SNO`, the carrier is returned to the empty pool

When an **empty return** is executed:
1. A `GET FROM` (empty pickup) instruction is emitted
2. If a **rest station** exists between the current position and the load station AND a loaded move will be ready before the carrier returns, the carrier parks at the rest station
3. Otherwise the carrier travels directly back to the load station

#### 3.6.4 Seeding New Loads

Whenever a carrier becomes available (freed from unload or returned from empty), the engine **attempts to seed** a new load at the Load Station:

```python
if LOAD_SNO not in tank_contents and fb_pool and next_load_idx < TOTAL_SIM_LOADS:
    → assign next carrier + load ID to LOAD station
    → record entry_time = clock
```

### 3.7 Load ID Scheme

The total simulation processes `N_WARMUP + num_loads + N_WARMUP` loads:

| Range | Load ID | Purpose |
|---|---|---|
| First `n_flightbars` loads | 901, 902, 903... | Pipeline warmup — fills the system |
| Next `num_loads` loads | 1, 2, 3 ... | **Real production loads** — used for analysis |
| Final `n_flightbars` loads | 101, 102, 103... | Post-warmup — drains the system cleanly |

Analytics filters to IDs 1–99 for steady-state metrics.

### 3.8 Output Format

The simulation produces a list of rows with the following columns:

| Column | Description |
|---|---|
| `PROJECT ID` | Plant identifier |
| `Program ID` | Program number |
| `Wagon` | Wagon performing this step |
| `Step No` | Sequential instruction number |
| `Command` | `GET FROM`, `PUT ON`, or `WAIT FOR SEC` |
| `Value` | Target station number or wait duration (seconds) |
| `LoadID` | Load identifier |
| `FlightBar` | Carrier number (FB1, FB2...) |
| `AccumulatedTime` | Cumulative elapsed time (seconds) |
| `TravelTime` | Travel time for this instruction (seconds) |
| `WaitTime` | Wait duration for this instruction (seconds) |
| `CollisionFlag` | `NORMAL`, `PROXIMITY`, or `COLLISION` |

### 3.9 Algorithm Summary (Pseudocode)

```
INITIALIZE stations, wagon speeds, alt_tank groups
COMPUTE target_cycle_time = max(bottlenecks)
SEED first load at LOAD_SNO

LOOP until all loads processed:
    FOR each occupied station:
        SCORE candidate loaded move (violations + pickup time)
    FOR each empty carrier at unload:
        SCORE candidate empty return (violations + arrival time)
    
    SELECT best action (prefer loaded moves)
    
    IF loaded move:
        EMIT WAIT if load not ready
        EMIT GET FROM pickup_station
        EMIT PUT ON destination_station
        IF destination = UNLOAD: return carrier to empty pool
    
    IF empty return:
        EMIT GET FROM empty_station
        EMIT PUT ON load_station (or rest_station if available)
    
    TRY seed new load at LOAD_SNO
END LOOP

RETURN instruction list
```

---

## 4. Analytics Engine

The analytics function `calculate_actual_dip_times()` post-processes the generated sequence to compute **actual dip durations** experienced by each load at each station.

### 4.1 Method

1. Scan all `PUT ON` events → record as **DipIn** for (station, load) pair
2. Scan all `GET FROM` events → record as **DipOut** for (station, load) pair
3. For each pair: `Actual Dip = DipOut − DipIn`
4. Compare against `Target Dip`, `Min Dip`, `Max Dip` from `stationMaster`
5. Assign status: `✅ PASS`, `❌ FAIL`, or `⬜ N/A`

### 4.2 Computed KPIs

| KPI | Formula |
|---|---|
| **Actual Cycle Time** | Average time between consecutive unload events at the last station |
| **Target Cycle Time** | `max_cycle_time` from configuration (theoretical bottleneck) |
| **Average Lead Time** | Average of `(last DipOut − first DipIn)` per load |
| **Throughput** | `3600 / Actual_Cycle_Time` (loads per hour) |
| **Uniformity Spread** | `Max Actual Dip − Min Actual Dip` per station |
| **Bottleneck Detection** | Stations with average variance > 10 seconds are flagged |

### 4.3 Way-Time Diagram

The analytics page renders an interactive **Way-Time (Gantt) diagram** plotting Load ID (Y-axis) against time (X-axis). Each colored horizontal bar represents one load's residence time at one station. This allows visual identification of bottlenecks, overlapping waits, and pipeline imbalances.

---

## 5. MongoDB Database Structure

**Database Name:** `TankFlowAi`  
**Connection:** `mongodb://localhost:27017`  
**Unique Linking Key:** `config_name` (shared across all 5 collections)

### 5.1 Common Document Envelope

Every document in every collection follows this outer structure:

```json
{
  "_id":         ObjectId("..."),
  "config_name": "Plant_A_Line1",
  "saved_at":    "2026-05-28T16:45:00.000Z",
  "isDeleted":   false,
  "data":        [ { ... row objects ... } ]
}
```

### 5.2 Collection: `stationMaster`

Stores tank and station configuration.

```json
{
  "data": [
    {
      "project_id":      "SMRT",
      "station_no":      9,
      "process_name":    "ZINC PHOSPHATING",
      "critical_status": "HIGH",
      "distance_mm":     8100,
      "dip_time_sec":    750.0,
      "min_dip_time_sec":700.0,
      "max_dip_time_sec":900.0,
      "Row":             1,
      "station_type":    "TANK"
    }
  ]
}
```

| Field | Type | Description |
|---|---|---|
| `project_id` | String | Plant/project identifier |
| `station_no` | Integer | Station number in process sequence |
| `process_name` | String | Chemical bath / process label |
| `critical_status` | String | `HIGH`, `MEDIUM`, or `LOW` criticality |
| `distance_mm` | Float | Absolute distance from plant origin (mm) |
| `dip_time_sec` | Float | Target immersion time (seconds) |
| `min_dip_time_sec` | Float | Minimum acceptable dip time (seconds) |
| `max_dip_time_sec` | Float | Maximum acceptable dip time (seconds) |
| `Row` | Integer | Physical row number for multi-row plants |
| `station_type` | String | `LOAD`, `UNLOAD`, or `TANK` |

### 5.3 Collection: `wagonMaster`

Stores hoist / transporter configuration.

```json
{
  "data": [
    {
      "Plant_ID":              1,
      "Row_Number":            1,
      "Wagon_No":              1,
      "Superfast_Speed":       25.0,
      "Fast_Speed":            15.0,
      "Slow_Speed":            5.0,
      "Lift_Time":             12.0,
      "Lower_Time":            12.0,
      "Minimum_Station_No":    1,
      "Maximum_Station_No":    13,
      "Basic_Position":        1,
      "Wagon_Length (mm)":     3000,
      "Safety_Buffer (mm)":    500,
      "Size Factor":           1.0,
      "Station_Occupy_Factor": 1.0
    }
  ]
}
```

| Field | Type | Description |
|---|---|---|
| `Plant_ID` | Integer | Plant identifier |
| `Row_Number` | Integer | Operational row |
| `Wagon_No` | Integer | Unique wagon/hoist number |
| `Superfast_Speed` | Float | Empty return speed (m/min) |
| `Fast_Speed` | Float | Loaded travel speed (m/min) |
| `Slow_Speed` | Float | Precision positioning speed (m/min) |
| `Lift_Time` | Float | Vertical lift duration (seconds) |
| `Lower_Time` | Float | Vertical lower duration (seconds) |
| `Minimum_Station_No` | Integer | Leftmost reachable station |
| `Maximum_Station_No` | Integer | Rightmost reachable station |
| `Basic_Position` | Integer | Default parking station |
| `Wagon_Length (mm)` | Float | Wagon length for collision check |
| `Safety_Buffer (mm)` | Float | Minimum inter-wagon gap |
| `Size Factor` | Float | Scaling factor (default 1.0) |
| `Station_Occupy_Factor` | Float | Station slots occupied |

### 5.4 Collection: `CrosstrollyMaster`

Stores cross-trolley (row transfer device) configuration.

```json
{
  "data": [
    {
      "ID":               1,
      "Plant_ID":         1,
      "CrossTrolleyNo":   1,
      "Row1StationNo":    13,
      "Row2StationNo":    14,
      "Speed":            8.0
    }
  ]
}
```

| Field | Type | Description |
|---|---|---|
| `ID` | Integer | Record identifier |
| `Plant_ID` | Integer | Plant identifier |
| `CrossTrolleyNo` | Integer | Cross-trolley unit number |
| `Row1StationNo` | Integer | Transfer pickup station (Row 1) |
| `Row2StationNo` | Integer | Transfer delivery station (Row 2) |
| `Speed` | Float | Transfer movement speed (m/min) |

### 5.5 Collection: `SequnceMaster`

Stores the complete generated PLC instruction sequence.

```json
{
  "data": [
    {
      "PROJECT ID":      "SMRT",
      "Program ID":      1,
      "Wagon":           1,
      "Step No":         47,
      "Command":         "PUT ON",
      "Value":           9,
      "LoadID":          3,
      "FlightBar":       "FB2",
      "AccumulatedTime": 1847.4,
      "TravelTime":      38.2,
      "WaitTime":        0.0,
      "CollisionFlag":   "NORMAL"
    }
  ]
}
```

| Field | Type | Description |
|---|---|---|
| `Step No` | Integer | Sequential instruction number |
| `Command` | String | `GET FROM`, `PUT ON`, or `WAIT FOR SEC` |
| `Value` | Number | Target station number or wait duration |
| `LoadID` | Integer | Load identifier (1–N for production loads) |
| `FlightBar` | String | Carrier ID (e.g. `FB1`, `FB2`) |
| `AccumulatedTime` | Float | Total elapsed simulation time at this step |
| `TravelTime` | Float | Movement duration for this step (seconds) |
| `WaitTime` | Float | Hold duration for this step (seconds) |
| `CollisionFlag` | String | `NORMAL`, `PROXIMITY`, or `COLLISION` |

### 5.6 Collection: `dipTimeMaster`

Stores computed dip time analytics per load per station.

```json
{
  "data": [
    {
      "Station No":   9,
      "Station Name": "ZINC PHOSPHATING",
      "LoadID":       3,
      "FlightBar":    "2",
      "DipIn Time":   1450.0,
      "DipOut Time":  2200.0,
      "Actual Dip":   750.0,
      "Target Dip":   750.0,
      "Min Dip (s)":  700.0,
      "Max Dip (s)":  900.0,
      "Variance":     "+0.0s",
      "Status":       "✅ PASS"
    }
  ]
}
```

| Field | Type | Description |
|---|---|---|
| `Station No` | Integer | Station number |
| `Station Name` | String | Process name |
| `LoadID` | Integer | Load identifier |
| `FlightBar` | String | Carrier number |
| `DipIn Time` | Float | Time load entered tank (seconds from simulation start) |
| `DipOut Time` | Float | Time load exited tank (seconds from simulation start) |
| `Actual Dip` | Float | `DipOut − DipIn` (seconds) |
| `Target Dip` | Float | Configured target (seconds) |
| `Min Dip (s)` | Float | Lower tolerance bound (seconds) |
| `Max Dip (s)` | Float | Upper tolerance bound (seconds) |
| `Variance` | String | `Actual − Target` formatted as `+/-Xs` |
| `Status` | String | `✅ PASS`, `❌ FAIL`, or `⬜ N/A` |

### 5.7 Entity Relationship Diagram

```
                    ┌──────────────────┐
                    │   config_name    │  ← Unique linking key
                    └────────┬─────────┘
                             │
           ┌─────────────────┼───────────────────┐
           │                 │                   │
     ┌─────▼──────┐   ┌──────▼──────┐   ┌────────▼──────┐
     │stationMaster│  │wagonMaster  │   │CrosstrollyMast│
     │(13 stations)│  │(1-N wagons) │   │(0-N trolleys) │
     └─────────────┘  └─────────────┘   └───────────────┘
           │
     ┌─────▼────────────────────────────────────────────┐
     │                  SequnceMaster                   │
     │   (N × M instruction steps: GET/PUT/WAIT)        │
     └─────────────────────────┬────────────────────────┘
                               │
                    ┌──────────▼─────────┐
                    │   dipTimeMaster    │
                    │  (one row per      │
                    │   load × station)  │
                    └────────────────────┘
```

---

## 6. Role-Based Access Control (RBAC)

The system is designed with two distinct roles. Access is enforced at the navigation and page routing level.

### 6.1 User Role — Plant Operator

A **User** is a plant engineer or operator who uses the system to configure, simulate, and analyse production scheduling.

| Tab / Feature | User Access |
|---|---|
| ⚙️ **Configuration** | ✅ Full Access |
| — Wagon Settings editor | ✅ |
| — Station Data editor | ✅ |
| — Crosstrolley Data editor | ✅ |
| — Upload CSVs | ✅ |
| — Run Physics Calculation | ✅ |
| 📊 **Execution** | ✅ Full Access |
| — View generated sequence | ✅ |
| — Filter steady-state loads | ✅ |
| — Download Sequence CSV | ✅ |
| 📈 **Analysis** | ✅ Full Access |
| — Dip Time KPIs | ✅ |
| — Uniformity Table | ✅ |
| — Way-Time Gantt Diagram | ✅ |
| — Bottleneck Recommendations | ✅ |
| — Download Excel Report | ✅ |
| ☁️ **Saved Configs** | ❌ No Access |
| 👥 **User Management** | ❌ No Access |
| 🔑 **Admin Panel** | ❌ No Access |

**User Workflow:**
```
Login → Configuration (enter data) → Run Engine → Execution (review steps) → Analysis (review KPIs) → Download Report
```

---

### 6.2 Admin Role — System Administrator

An **Admin** is a plant manager or IT administrator responsible for configuration management, user accounts, and system oversight.

| Tab / Feature | Admin Access |
|---|---|
| ⚙️ **Configuration** | ✅ Full Access |
| 📊 **Execution** | ✅ Full Access |
| 📈 **Analysis** | ✅ Full Access |
| ☁️ **Saved Configs** | ✅ Full Access |
| — View all saved configurations | ✅ |
| — Load a saved configuration | ✅ |
| — Delete a saved configuration | ✅ |
| — Preview stationMaster data | ✅ |
| — Preview wagonMaster data | ✅ |
| — Preview SequnceMaster steps | ✅ |
| — Preview dipTimeMaster log | ✅ |
| 👥 **User Management** | ✅ Full Access |
| — Create new User accounts | ✅ |
| — Create new Admin accounts | ✅ |
| — Deactivate / reset accounts | ✅ |
| — View login audit trail | ✅ |

**Admin Workflow:**
```
Login → Saved Configs (review/manage plant configurations) → User Management (add/remove accounts)
```

---

### 6.3 RBAC Design — Proposed `usersMaster` Collection

To support role management, a sixth MongoDB collection is proposed:

**Collection:** `usersMaster`

```json
{
  "_id":          ObjectId("..."),
  "email":        "engineer@plant.com",
  "name":         "Aditi Salvi",
  "org":          "Demo Plant",
  "role":         "user",
  "password_hash":"$2b$12$...",
  "created_at":   "2026-05-28T10:00:00Z",
  "is_active":    true,
  "created_by":   "admin@plant.com"
}
```

| Field | Type | Description |
|---|---|---|
| `email` | String | Unique login identifier |
| `name` | String | Display name |
| `org` | String | Organisation / plant name |
| `role` | String | `"user"` or `"admin"` |
| `password_hash` | String | Bcrypt-hashed password |
| `created_at` | String | Account creation timestamp |
| `is_active` | Boolean | `false` = account suspended |
| `created_by` | String | Email of admin who created account |

### 6.4 Navigation Guard Logic

```python
# index.py routing pseudocode

role = st.session_state.get("user_role", "user")

pages_for_user = ["configuration", "execution", "analysis"]
pages_for_admin = ["configuration", "execution", "analysis", "saved_configs", "user_management"]

allowed_pages = pages_for_admin if role == "admin" else pages_for_user

if current_page not in allowed_pages:
    st.error("Access Denied. You do not have permission to view this page.")
    st.stop()
```

---

## 7. Data Flow Diagram

```
                CSV Files / Manual Entry
                         │
                         ▼
               ┌──────────────────┐
               │  Configuration   │
               │  Tab (User)      │
               │                  │
               │  Wagon Data      │
               │  Station Data    │
               │  Crosstrolley    │
               └────────┬─────────┘
                        │  standardize_*_df()
                        ▼
               ┌──────────────────┐
               │  VAdvanced16.py  │
               │                  │
               │ generate_seq()   │──────────────┐
               └──────────────────┘              │
                        │                        │
                        ▼                        ▼
               ┌──────────────────┐    ┌─────────────────┐
               │  Execution Tab   │    │  MongoDB Save   │
               │  (User)          │    │  (all 5 tables) │
               │                  │    └────────┬────────┘
               │  Step Table      │             │
               │  Collision View  │    ┌────────▼────────┐
               │  CSV Download    │    │  Saved Configs  │
               └──────────────────┘    │  Tab (Admin)    │
                        │              └─────────────────┘
                        │
                        ▼
               ┌──────────────────┐
               │  Analysis Tab    │
               │  (User)          │
               │                  │
               │  calc_dip_times()│
               │  KPI Dashboard   │
               │  Way-Time Chart  │
               │  Excel Report    │
               └──────────────────┘
```

---

## 8. Glossary

| Term | Definition |
|---|---|
| **FlightBar / Carrier** | The physical hook/bar that hangs from the wagon and holds the production load |
| **Wagon / Hoist** | The motorised transport device that moves horizontally along the tank line and lifts/lowers carriers |
| **Dip Time** | Duration a load is immersed in a chemical bath |
| **Warmup Load** | A simulated load (ID 900+) used to fill the pipeline before production begins |
| **Steady-State Load** | A real production load (ID 1–99) used for performance analysis |
| **Post-Warmup Load** | A trailing load (ID 100+) used to cleanly drain the pipeline |
| **Cycle Time** | Time between successive loads exiting the unload station |
| **Bottleneck** | The station or process group that limits throughput — its `dip + travel` is longest |
| **Alternative Tank** | Two or more tanks sharing the same `Process_NO`, used for load balancing |
| **Load Balancing** | Distributing successive loads across parallel tanks of the same type |
| **WAIT FOR SEC** | An instruction telling the wagon to pause and hold its position for N seconds |
| **GET FROM** | An instruction to travel to a station and lift (pick up) the load |
| **PUT ON** | An instruction to travel to a station and lower (place) the load |
| **Collision Flag** | A marker in the sequence indicating proximity or collision risk between wagons |
| **config_name** | The unique string key linking all 5 MongoDB collections for one saved plant configuration |
| **isDeleted** | Soft-delete flag — records are never physically removed from MongoDB |

---

*© 2026 TankFlowAi — Advanced Industrial Automation. Prepared for Project Report.*
