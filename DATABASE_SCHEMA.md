# TankFlowAi — MongoDB Database Schema

**Database:** `TankFlowAi`  
**Connection:** `mongodb://localhost:27017`  
**Helper File:** `mongo_db.py`  

The database uses 6 collections in MongoDB. The first 5 collections share `config_name` as the unique linking key, while the 6th collection (`userMaster`) stores user credentials and roles for authentication and access control.

---

## Common Fields (present in every collection)

| Field | Type | Description |
|---|---|---|
| `_id` | ObjectId | Auto-generated MongoDB document ID |
| `config_name` | String | **Unique key** linking all 5 tables |
| `saved_at` | String (ISO 8601) | UTC timestamp of last save e.g. `2026-05-17T10:00:00` |
| `isDeleted` | Boolean | Soft-delete flag (`false` = active, `true` = hidden) |
| `data` | Array of Objects | The actual table rows (see per-collection fields below) |

---

## 1. `stationMaster`

Stores station / tank configuration (uploaded via Station CSV).

| Field (inside `data[]`) | Type | Description |
|---|---|---|
| `project_id` | String | Project identifier |
| `station_no` | Integer | Station number |
| `process_name` | String | Name of the process at this station |
| `critical_status` | String | Criticality level (e.g. `Critical`, `Normal`) |
| `distance_mm` | Float | Distance from previous station in mm |
| `dip_time_sec` | Float | Target dip time in seconds |
| `min_dip_time_sec` | Float | Minimum allowed dip time in seconds |
| `max_dip_time_sec` | Float | Maximum allowed dip time in seconds |
| `Row` | Integer | Physical row number in the plant |
| `station_type` | String | Type of station (e.g. `PROCESS`, `LOAD`, `UNLOAD`) |

---

## 2. `wagonMaster`

Stores wagon (hoist) configuration (uploaded via Wagon CSV).

| Field (inside `data[]`) | Type | Description |
|---|---|---|
| `Plant_ID` | Integer | Plant identifier |
| `Row_Number` | Integer | Row the wagon operates on |
| `Wagon_No` | Integer | Wagon number |
| `Superfast_Speed` | Float | Superfast travel speed (mm/s) |
| `Fast_Speed` | Float | Fast travel speed (mm/s) |
| `Slow_Speed` | Float | Slow travel speed (mm/s) |
| `Lift_Time` | Float | Time to lift a load (seconds) |
| `Lower_Time` | Float | Time to lower a load (seconds) |
| `Minimum_Station_No` | Integer | Leftmost station this wagon can reach |
| `Maximum_Station_No` | Integer | Rightmost station this wagon can reach |
| `Basic_Position` | Integer | Home/park station number |
| `Wagon_Length (mm)` | Float | Physical length of the wagon in mm |
| `Safety_Buffer (mm)` | Float | Minimum gap between wagons in mm |
| `Size Factor` | Float | Size scaling factor (default `1.0`) |
| `Station_Occupy_Factor` | Float | How many station slots this wagon occupies |

---

## 3. `CrosstrollyMaster`

Stores crosstrolley configuration (uploaded via Crosstrolley CSV).

| Field (inside `data[]`) | Type | Description |
|---|---|---|
| `ID` | Integer | Record identifier |
| `Plant_ID` | Integer | Plant identifier |
| `CrossTrolleyNo` | Integer | Crosstrolley unit number |
| `Row1StationNo` | Integer | Station number on Row 1 side |
| `Row2StationNo` | Integer | Station number on Row 2 side |
| `Speed` | Float | Transfer speed (mm/s) |

---

## 4. `SequnceMaster`

Stores the generated instruction sequence produced by the scheduler engine.

| Field (inside `data[]`) | Type | Description |
|---|---|---|
| `PROJECT ID` | String | Project identifier |
| `Program ID` | Integer | Program number |
| `Wagon` | Integer | Wagon number performing the instruction |
| `Step No` | Integer | Sequential step number |
| `Command` | String | Instruction type (`GET FROM`, `PUT ON`, `WAIT FOR SEC`) |
| `Value` | Integer / Float | Target station number or wait duration |
| `LoadID` | String | Load identifier (e.g. `L1`, `L2`, `W901`) |
| `FlightBar` | Integer | FlightBar (carrier) number |
| `TravelTime` | Float | Travel time for this step (seconds) |
| `WaitTime` | Float | Wait time for this step (seconds) |
| `AccumulatedTime` | Float | Cumulative time from simulation start (seconds) |
| `CollisionFlag` | String | `""`, `PROXIMITY`, or `COLLISION` |

---

## 5. `dipTimeMaster`

Stores the actual dip-time analytics log computed from the generated sequence.

| Field (inside `data[]`) | Type | Description |
|---|---|---|
| `FlightBar` | Integer | FlightBar (carrier) number |
| `LoadID` | String | Load identifier (e.g. `L1`, `L2`) |
| `Station No` | Integer | Station number |
| `Station Name` | String | Process name at this station |
| `DipIn Time` | Float | Time the load entered the tank (seconds) |
| `DipOut Time` | Float | Time the load exited the tank (seconds) |
| `Actual Dip` | Float | Actual dip duration = DipOut − DipIn (seconds) |
| `Target Dip` | Float | Target dip time from station config (seconds) |
| `Min Dip (s)` | Float | Minimum allowed dip time (seconds) |
| `Max Dip (s)` | Float | Maximum allowed dip time (seconds) |
| `Variance` | Float | Actual Dip − Target Dip (seconds) |
| `Status` | String | `OK`, `SHORT`, or `OVER` |

---

## 6. `userMaster`

Stores user accounts for authentication and Role-Based Access Control (RBAC). Unlike the first 5 collections, this collection stores flat user documents instead of nesting them inside a `data[]` array linked by `config_name`.

| Field | Type | Description |
|---|---|---|
| `_id` | ObjectId | Auto-generated MongoDB document ID |
| `email` | String | Unique login identifier (email address, stored in lowercase) |
| `name` | String | User's full display name |
| `number` | String | Contact number |
| `role` | String | User role (e.g. `Admin`, `Engineer`) |
| `password` | String | User password |
| `isActive` | Boolean | Account status flag (`true` = active, `false` = suspended) |
| `saved_at` | String (ISO 8601) | Account creation timestamp (UTC) |
| `updated_at` | String (ISO 8601) | Account last update timestamp (UTC) |

---

## Relationship Diagram

```mermaid
erDiagram
    userMaster {
        ObjectId _id PK
        string email UK "Unique Email"
        string name
        string number
        string role
        string password
        boolean isActive
        string saved_at
        string updated_at
    }

    stationMaster {
        ObjectId _id PK
        string config_name UK "Logical Link Key"
        string saved_at
        boolean isDeleted
        list data "contains stationMaster_data"
    }

    stationMaster_data {
        string project_id
        int station_no PK
        string process_name
        string critical_status
        float distance_mm
        float dip_time_sec
        float min_dip_time_sec
        float max_dip_time_sec
        int Row
        string station_type
    }

    wagonMaster {
        ObjectId _id PK
        string config_name UK "Logical Link Key"
        string saved_at
        boolean isDeleted
        list data "contains wagonMaster_data"
    }

    wagonMaster_data {
        int Plant_ID
        int Row_Number
        int Wagon_No PK
        float Superfast_Speed
        float Fast_Speed
        float Slow_Speed
        float Lift_Time
        float Lower_Time
        int Minimum_Station_No
        int Maximum_Station_No
        int Basic_Position
        float Wagon_Length
        float Safety_Buffer
        float Size_Factor
        float Station_Occupy_Factor
    }

    CrosstrollyMaster {
        ObjectId _id PK
        string config_name UK "Logical Link Key"
        string saved_at
        boolean isDeleted
        list data "contains CrosstrollyMaster_data"
    }

    CrosstrollyMaster_data {
        int ID PK
        int Plant_ID
        int CrossTrolleyNo
        int Row1StationNo
        int Row2StationNo
        float Speed
    }

    SequnceMaster {
        ObjectId _id PK
        string config_name UK "Logical Link Key"
        string saved_at
        boolean isDeleted
        list data "contains SequnceMaster_data"
    }

    SequnceMaster_data {
        string PROJECT_ID
        int Program_ID
        int Wagon FK
        int Step_No PK
        string Command
        float Value
        string LoadID FK
        int FlightBar FK
        float TravelTime
        float WaitTime
        float AccumulatedTime
        string CollisionFlag
    }

    dipTimeMaster {
        ObjectId _id PK
        string config_name UK "Logical Link Key"
        string saved_at
        boolean isDeleted
        list data "contains dipTimeMaster_data"
    }

    dipTimeMaster_data {
        int FlightBar FK
        string LoadID PK
        int Station_No PK
        string Station_Name
        float DipIn_Time
        float DipOut_Time
        float Actual_Dip
        float Target_Dip
        float Min_Dip
        float Max_Dip
        float Variance
        string Status
    }

    stationMaster ||--o{ stationMaster_data : "contains"
    wagonMaster ||--o{ wagonMaster_data : "contains"
    CrosstrollyMaster ||--o{ CrosstrollyMaster_data : "contains"
    SequnceMaster ||--o{ SequnceMaster_data : "contains"
    dipTimeMaster ||--o{ dipTimeMaster_data : "contains"

    %% Logical Relationships
    stationMaster ||--|| wagonMaster : "linked by config_name"
    stationMaster ||--|| CrosstrollyMaster : "linked by config_name"
    stationMaster ||--|| SequnceMaster : "linked by config_name"
    stationMaster ||--|| dipTimeMaster : "linked by config_name"
```

---

## Setup

```bash
# 1. Install MongoDB Community Edition
#    https://www.mongodb.com/try/download/community

# 2. Install Python driver
pip install pymongo

# 3. Run the app — TankFlowAi DB is created automatically on first save
streamlit run v16_gui.py
```
