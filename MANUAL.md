# TankFlowAi — User Manual

## How to Run

```bash
streamlit run app.py
```

This opens the **main entry point** in your browser. You'll land on the **Sign In** page.

### Default Login Credentials

| Email | Password | Role |
|---|---|---|
| `admin@gmail.com` | `admin@123` | Admin |
| `user@gmail.com` | `user@123` | Engineer |

These users are created automatically in MongoDB on first run.

---

## Pages

### 1. Sign In (`pages/01_Sign_In.py`)
- First page shown when you open the app
- Authenticates against MongoDB `userMaster` table
- Enter email + password → click **Sign In to Workspace**
- On success you see a welcome card with buttons:
  - **Workspace** — opens the main app (all users)
  - **Admin Panel** — only shown if your role is `Admin`
  - **Sign Out** — clears session

### 2. Workspace (`pages/02_Workspace.py`)
- Main app with 3 tabs: **Configuration**, **Execution**, **Analysis**
- **Navbar** (fixed at top):
  - Left: 🏭 TankFlowAi brand
  - Right: 👋 Your Name + role badge | 🚪 Sign Out
- **Configuration tab** — set up wagons, stations, crosstrolleys, run the scheduling engine
- **Execution tab** — view generated sequence, collision detection, download CSV
- **Analysis tab** — dip time analytics, KPIs, Gantt chart, export report

### 3. Admin Panel (`pages/03_Admin_Panel.py`)
- Only accessible if your role is `Admin`
- Two tabs:
  - **Saved Configs** — view, load, delete saved configurations from MongoDB
  - **User Management** — create, edit, search, delete users
- **Navbar** (fixed at top):
  - Left: 🔧 TankFlowAi Admin brand
  - Right: 👋 Admin Name + role badge | 🚪 Sign Out

---

## Role-Based Access

| Role | Can Access |
|---|---|
| `Admin` | Sign In → Workspace + Admin Panel |
| `Engineer` | Sign In → Workspace only |
| `Operator` | Sign In → Workspace only |
| `Viewer` | Sign In → Workspace only |

Roles are set in the **Admin Panel → User Management** when creating/editing users.

---

## Key Files

| File | Purpose |
|---|---|
| `app.py` | Entry point — multipage router |
| `pages/01_Sign_In.py` | Login page |
| `pages/02_Workspace.py` | Main workspace (Configuration, Execution, Analysis) |
| `pages/03_Admin_Panel.py` | Admin panel |
| `mongo_db.py` | MongoDB CRUD + authentication |
| `shared_utils.py` | Shared CSS, session state, data standardizers |
| `VAdvanced16.py` | Core scheduling engine |
| `configuration.py` | Config tab logic |
| `execution.py` | Execution tab logic |
| `analysis.py` | Analysis tab logic |

---

## Database

- **MongoDB** running on `localhost:27017`
- Database name: `TankFlowAi`
- Collections:
  - `stationMaster` — station/tank config
  - `wagonMaster` — wagon config
  - `CrosstrollyMaster` — crosstrolley config
  - `SequnceMaster` — generated sequences
  - `dipTimeMaster` — dip time analytics
  - `userMaster` — user accounts (email, password, role)

---

## Authentication Flow

1. User opens `app.py` → redirected to Sign In
2. Enters email + password → checked against `userMaster` in MongoDB
3. On success → session stores user info + auth flag
4. Session persists across pages (Workspace, Admin Panel)
5. Click **Sign Out** → session cleared → back to Sign In
