# TankFlowAi Sequence Diagrams

## 0. User vs Admin Access (Role-Based Access Control)

```mermaid
sequenceDiagram
    actor User as User (Engineer/Operator/Viewer)
    actor Admin as Admin
    participant App as app.py (Entry)
    participant Login as 01_Sign_In.py
    participant Auth as mongo_db (authenticate_user)
    participant DB as MongoDB (TankFlowAi)
    participant Session as Streamlit Session
    participant Workspace as 02_Workspace.py
    participant Config as Configuration Tab
    participant Engine as VAdvanced16.py
    participant Exec as Execution Tab
    participant Analysis as Analysis Tab
    participant AdminPanel as 03_Admin_Panel.py
    participant UserMgmt as User Management Tab
    participant SavedCfg as Saved Configs Tab

    Note over User,Admin: Both User and Admin start at Login

    User->>Login: Enter credentials (email + password)
    Admin->>Login: Enter credentials (email + password)
    Login->>Auth: authenticate_user()
    Auth->>DB: Query userMaster collection
    DB-->>Auth: User doc (name, email, role, isActive)
    Auth-->>Login: {user: {name, email, role, ...}}
    Login->>Session: Set authenticated=True, user data
    Login-->>User: Welcome card + "Workspace" button only
    Login-->>Admin: Welcome card + "Workspace" + "Admin Panel" buttons

    Note over User: === USER CAN ACCESS ===

    User->>Workspace: Click "Workspace" button
    activate Workspace
    Workspace-->>User: Show navbar + 3 Tabs: Config | Execution | Analysis
    deactivate Workspace

    User->>Config: Switch to Configuration tab
    activate Config
    Config-->>User: Edit/upload Wagon Settings, Station Data, Crosstrolley Data
    User->>Config: Enter config_name + click "START PHYSICS CALCULATION"
    Config->>Engine: generate_sequence_from_data()
    Engine-->>Config: Sequence data
    Config->>Config: Save to Session + CSV cache
    Config->>Config: Save to MongoDB (if available)
    Config-->>User: "Done! Generated N steps"
    deactivate Config

    User->>Exec: Switch to Execution tab
    activate Exec
    Exec->>Session: Read sequence from session
    Exec-->>User: Show PLC instruction table + Download CSV button
    deactivate Exec

    User->>Analysis: Switch to Analysis tab
    activate Analysis
    Analysis->>Engine: calculate_actual_dip_times()
    Engine-->>Analysis: Dip time data
    Analysis-->>User: Show KPI metrics, Dip Time Uniformity, Way-Time Diagram, Bottleneck Insights, Wagon Utilization, Download Excel Report
    deactivate Analysis

    Note over Admin: === ADMIN CAN ACCESS EVERYTHING ABOVE + ===

    Admin->>Workspace: Click "Workspace" button
    activate Workspace
    Workspace-->>Admin: Show navbar + 3 Tabs: Config | Execution | Analysis
    deactivate Workspace

    Admin->>AdminPanel: Click "Admin Panel" button
    activate AdminPanel
    AdminPanel->>Session: Check role == "Admin"
    AdminPanel-->>Admin: Show navbar + 2 tabs: Saved Configs | User Management

    Admin->>SavedCfg: Switch to Saved Configs tab
    activate SavedCfg
    SavedCfg->>DB: list_configs() — query stationMaster
    DB-->>SavedCfg: All saved config names
    SavedCfg-->>Admin: Show config table with Load / Delete buttons
    Admin->>SavedCfg: Select config + Click "Load Config"
    SavedCfg->>DB: load_config(config_name) — fetch all 5 collections
    DB-->>SavedCfg: tanks_df, wagon_df, crosstrolly_df, sequence_df, dip_df
    SavedCfg->>Session: Override current session data
    SavedCfg-->>Admin: "Config loaded! Go to main app."
    Admin->>SavedCfg: Select config + Click "Delete Config"
    SavedCfg->>DB: delete_config() — soft delete (isDeleted=True)
    DB-->>SavedCfg: Acknowledged
    SavedCfg-->>Admin: "Config deleted"
    deactivate SavedCfg

    Admin->>UserMgmt: Switch to User Management tab
    activate UserMgmt
    UserMgmt->>DB: list_users() — query userMaster
    DB-->>UserMgmt: All users
    UserMgmt-->>Admin: Show user list + Create/Edit form
    Admin->>UserMgmt: Fill form + Click "CREATE USER"
    UserMgmt->>DB: save_user() — upsert userMaster
    DB-->>UserMgmt: Acknowledged
    UserMgmt-->>Admin: "User created!"
    Admin->>UserMgmt: Click "Edit" on existing user
    UserMgmt-->>Admin: Show pre-filled edit form
    Admin->>UserMgmt: Modify fields + Click "UPDATE USER"
    UserMgmt->>DB: save_user() — upsert with changes
    DB-->>UserMgmt: Acknowledged
    UserMgmt-->>Admin: "User updated!"
    Admin->>UserMgmt: Click "Delete" on existing user
    UserMgmt->>DB: delete_user() — set isActive=False
    DB-->>UserMgmt: Acknowledged
    UserMgmt-->>Admin: "User deactivated"
    deactivate UserMgmt
    deactivate AdminPanel

    Note over User,Admin: KEY: User sees only Production tabs. Admin sees Production tabs + Admin Panel for managing configs & users.
```

## 1. Authentication Flow

```mermaid
sequenceDiagram
    actor User
    participant SignIn as 01_Sign_In.py
    participant mongo as mongo_db.py
    participant DB as MongoDB (TankFlowAi)
    participant Session as Streamlit Session State

    User->>SignIn: Enter email & password + Click Sign In
    SignIn->>mongo: authenticate_user(email, password)
    mongo->>DB: Find user in userMaster collection
    DB-->>mongo: User document (or null)
    alt User not found
        mongo-->>SignIn: {"ok": False, "error": "No account found"}
        SignIn-->>User: Show error message
    else Account deactivated
        mongo-->>SignIn: {"ok": False, "error": "Account deactivated"}
        SignIn-->>User: Show error message
    else Password mismatch
        mongo-->>SignIn: {"ok": False, "error": "Incorrect password"}
        SignIn-->>User: Show error message
    else Success
        mongo-->>SignIn: {"ok": True, "user": {name, email, role}}
        SignIn->>Session: Set authenticated=True, user=result.user
        SignIn->>Session: Set login_time, last_activity
        SignIn-->>User: Show Welcome card with role-based buttons
        User->>SignIn: Click "Workspace" or "Admin Panel"
        SignIn->>Session: switch_page() to target
    end
```

## 2. Workspace Tab Navigation

```mermaid
sequenceDiagram
    actor User
    participant Workspace as 02_Workspace.py
    participant Session as Streamlit Session State
    participant shared as shared_utils.py
    participant Config as configuration.py
    participant Exec as execution.py
    participant Analysis as analysis.py

    User->>Workspace: Navigate to Workspace
    Workspace->>shared: inject_custom_styling()
    Workspace->>Session: Check authenticated?
    alt Not authenticated
        Workspace->>Session: switch_page(01_Sign_In.py)
    end
    Workspace->>shared: check_session_timeout()
    Workspace->>shared: init_session_state()
    shared->>Session: Load wagon_df, tanks_df, crosstrolly_df, results from CSV cache
    shared-->>Workspace: Session state initialized
    Workspace-->>User: Render navbar + 3 tabs

    alt Tab 1: Configuration
        Workspace->>Config: exec(configuration.py)
        Config-->>User: Show wagon editor, station editor, crosstrolley editor
    else Tab 2: Execution
        Workspace->>Exec: exec(execution.py)
        Exec-->>User: Show sequence table + download button
    else Tab 3: Analysis
        Workspace->>Analysis: exec(analysis.py)
        Analysis-->>User: Show dip times, KPIs, charts, Way-Time diagram
    end
```

## 3. Configuration & Engine Execution Flow

```mermaid
sequenceDiagram
    actor User
    participant Config as configuration.py
    participant Session as Streamlit Session State
    participant V16 as VAdvanced16.py
    participant mongo as mongo_db.py
    participant DB as MongoDB (TankFlowAi)
    participant Cache as CSV Files (_cache_*)

    User->>Config: Edit wagon/station/crosstrolley data
    User->>Config: Enter config_name + click "START PHYSICS CALCULATION"
    Config->>Session: Check config_name not empty
    Config->>mongo: list_configs() — check for duplicate name
    mongo->>DB: Query stationMaster for existing configs
    DB-->>mongo: List of config names
    mongo-->>Config: Config list
    alt Name already exists
        Config-->>User: Show error "name already exists"
    else Name is unique
        Config->>Config: Build wagon_config dict from edited_wagon_df
        Config->>V16: generate_sequence_from_data(tanks_list, wagon_config, num_loads, n_flightbars)
        activate V16
        V16->>V16: Build station dictionary from tanks_data
        V16->>V16: Extract wagon speeds (FAST_SPD, SUPER_SPD)
        V16->>V16: Identify alt-tanks (parallel stations)
        V16->>V16: Compute alt-tank dip compensation & uniform dips
        V16->>V16: Compute bottleneck cycle time (target_cycle_time)
        loop Simulation (max 100,000 iterations)
            V16->>V16: Score all candidate loaded moves (penalize deadline violations)
            V16->>V16: Score all candidate empty returns
            V16->>V16: Select best action (loaded move preferred)
            V16->>V16: Emit WAIT FOR SEC / GET FROM / PUT ON instructions
            V16->>V16: Seed new loads when carriers available
            alt All loads unloaded & no empty flightbars
                break Simulation complete
            end
        end
        V16-->>Config: Return sequence_data (list of rows)
        deactivate V16

        Config->>Session: Store sequence_df in session_state.results
        Config->>Cache: Save sequence → _cache_results.csv
        Config->>Cache: Save tanks → _cache_tanks.csv
        Config->>Cache: Save meta → _cache_meta.txt

        Config->>V16: calculate_actual_dip_times(tanks_list, sequence_data)
        V16-->>Config: Return dip_data (actual dip times per station per load)

        Config->>mongo: save_all(config_name, tanks_df, wagon_df, crosstrolly_df, sequence_df, dip_df)
        mongo->>mongo: Build 5 documents with shared config_name + uuid
        mongo->>DB: upsert stationMaster document
        mongo->>DB: upsert wagonMaster document
        mongo->>DB: upsert CrosstrollyMaster document
        mongo->>DB: upsert SequnceMaster document
        mongo->>DB: upsert dipTimeMaster document
        alt MongoDB available
            DB-->>mongo: Acknowledged
            mongo-->>Config: {"ok": True}
            Config-->>User: Show success "Generated N steps, saved as config_name"
        else MongoDB unavailable
            mongo-->>Config: {"ok": False, "error": "..."}
            Config-->>User: Show success but warn DB save failed
        end
    end
```

## 4. Execution Tab Flow

```mermaid
sequenceDiagram
    actor User
    participant Exec as execution.py
    participant Session as Streamlit Session State

    User->>Exec: Switch to Execution tab
    Exec->>Session: Read results (sequence_df)
    alt No results in session
        Exec-->>User: Show "No sequence generated yet"
    else Results available
        Exec->>Session: Read results from session_state
        Exec-->>User: Show instruction sequence table
        User->>Exec: Toggle "Steady-State Only" checkbox
        Exec->>Exec: Filter rows (remove warmup 900+, post-warmup 100+)
        Exec-->>User: Show filtered table
        User->>Exec: Click "Download Sequence (CSV)"
        Exec-->>User: Send CSV file
    end
```

## 5. Analysis Tab Flow

```mermaid
sequenceDiagram
    actor User
    participant Analysis as analysis.py
    participant Session as Streamlit Session State
    participant V16 as VAdvanced16.py

    User->>Analysis: Switch to Analysis tab
    Analysis->>Session: Read results (sequence_df) & tanks_df
    alt No results
        Analysis-->>User: Show "Generate sequence first"
    else Results available
        Analysis->>V16: calculate_actual_dip_times(tanks_list, sequence_list)
        V16->>V16: Parse GET FROM / PUT ON events per (station, load)
        V16->>V16: Compute actual dip = exit_time - entry_time
        V16->>V16: Compare target vs actual → PASS/FAIL status
        V16-->>Analysis: Return dip_data list

        Analysis->>Analysis: Compute KPIs
        Note over Analysis: Actual Cycle Time, Throughput, Avg Lead Time, Bottleneck

        Analysis-->>User: Show KPI metrics (4 columns)
        Analysis-->>User: Show Dip Time Uniformity table
        Analysis-->>User: Show Chronological Dip Log
        Analysis-->>User: Show FlightBar Cycle Summary
        Analysis-->>User: Show Bottleneck Insights
        Analysis-->>User: Show Cycle Time per Load Pair chart (Plotly bar)
        Analysis-->>User: Show Way-Time Diagram (Plotly Gantt)
        Analysis-->>User: Show Wagon Utilization chart
        Analysis-->>User: Show Wagon Execution Path timeline

        User->>Analysis: Click "Download Comprehensive Excel Report"
        Analysis->>Analysis: Build multi-sheet Excel (Sequence, Dip Log, FB Summary, Cycle Times, Way-Time)
        Analysis-->>User: Send Excel file
    end
```

## 6. Admin Panel Flow

```mermaid
sequenceDiagram
    actor Admin
    participant AdminPage as 03_Admin_Panel.py
    participant mongo as mongo_db.py
    participant DB as MongoDB (TankFlowAi)
    participant Session as Streamlit Session State

    Admin->>AdminPage: Navigate to Admin Panel
    AdminPage->>Session: Check role == "Admin"
    alt Not admin
        AdminPage-->>Admin: Show "Access Denied"
    else Is admin
        AdminPage-->>Admin: Show navbar + 2 tabs

        alt Tab 1: Saved Configs
            AdminPage->>mongo: list_configs()
            mongo->>DB: Find stationMaster (isDeleted != True)
            DB-->>mongo: Config list
            mongo-->>AdminPage: Config list
            AdminPage-->>Admin: Show config table
            Admin->>AdminPage: Select config + Click "Load Config"
            AdminPage->>mongo: load_config(config_name)
            mongo->>DB: Find all 5 collections by config_name
            DB-->>mongo: Documents
            mongo-->>AdminPage: DataFrames
            AdminPage->>Session: Set tanks_df, wagon_df, crosstrolly_df, results
            AdminPage-->>Admin: "Config loaded! Go to main app."
            Admin->>AdminPage: Select config + Click "Delete Config"
            AdminPage->>mongo: delete_config(config_name)
            mongo->>DB: Set isDeleted=True on all 5 collections
            DB-->>mongo: Acknowledged
            mongo-->>AdminPage: {"ok": True}
            AdminPage-->>Admin: "Config deleted"
        else Tab 2: User Management
            AdminPage->>mongo: list_users()
            mongo->>DB: Find all userMaster documents
            DB-->>mongo: User list
            mongo-->>AdminPage: User list
            AdminPage-->>Admin: Show user list + create/edit form
            Admin->>AdminPage: Fill form + Click "CREATE USER" / "UPDATE USER"
            AdminPage->>AdminPage: Validate fields (email format, password length)
            AdminPage->>mongo: save_user(name, email, number, role, password, isActive)
            mongo->>DB: Upsert userMaster document
            DB-->>mongo: Acknowledged
            mongo-->>AdminPage: {"ok": True}
            AdminPage-->>Admin: "User created/updated!"
            Admin->>AdminPage: Click "Delete" on a user
            AdminPage->>mongo: delete_user(email)
            mongo->>DB: Set isActive=False on user
            DB-->>mongo: Acknowledged
            mongo-->>AdminPage: {"ok": True}
            AdminPage-->>Admin: "User deactivated"
        end
    end
```

## 7. Scheduling Engine Detail (VAdvanced16)

```mermaid
sequenceDiagram
    participant Config as configuration.py
    participant V16 as VAdvanced16.py

    Config->>V16: generate_sequence_from_data(tanks_data, config, num_loads, n_flightbars)

    Note over V16: Phase 1: Station Indexing
    V16->>V16: Build stations dict with dist, dip, max_dip, stype, pno, Criticality

    Note over V16: Phase 2: Speed Extraction
    V16->>V16: Read FAST_SPD, SUPER_SPD, LIFT_T, LOWER_T from config

    Note over V16: Phase 3: Alt-Tank Load Balancing
    V16->>V16: Find duplicate pno stations (parallel alt-tanks)
    V16->>V16: Compute T_ref = dip + travel_to_next for each alt-tank group
    V16->>V16: Calculate uniform_dips for alt-tanks

    Note over V16: Phase 4: Bottleneck Estimation
    V16->>V16: target_cycle_time = max(dip + travel) across all stations/groups

    Note over V16: Phase 5: Simulation Loop
    loop max 100,000 iterations
        V16->>V16: _try_seed() — assign new load at LOAD_SNO if carrier available
        V16->>V16: Score all tank_contents for loaded moves
        Note over V16: Score = (deadline_violations, pickup_time)
        V16->>V16: Score all empty_fbs for empty returns
        alt No valid move found
            V16->>V16: Advance clock to next ready time + 0.1s
        else Empty move selected (fetch empty flightbar)
            V16->>V16: Travel empty to flightbar, PUT ON at LOAD_SNO or park
            V16->>V16: Emit "Get from", "Put on" instructions
        else Loaded move selected
            alt Wait needed (arrive before dip complete)
                V16->>V16: Emit "Wait for sec" instruction
            end
            V16->>V16: Travel to station, GET FROM, travel to dest, PUT ON
            V16->>V16: Emit "Get from", "Put on" instructions
            alt Dest == UNLOAD_SNO
                V16->>V16: unloaded_count++, add to empty_fbs
            else
                V16->>V16: Add load to tank_contents at dest
            end
        end
        alt All loads processed and no empty flightbars
            break
        end
    end

    V16-->>Config: Return sequence_data (list of rows with headers)
```
