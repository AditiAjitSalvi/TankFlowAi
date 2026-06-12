# References

## Frameworks & Libraries

| Technology | Purpose | Link |
|------------|---------|------|
| Python 3 | Programming language | https://www.python.org/ |
| Streamlit | Web UI framework | https://streamlit.io/ |
| Pandas | Data manipulation | https://pandas.pydata.org/ |
| Plotly | Interactive charts (Way-Time, Cycle Time, Utilization) | https://plotly.com/python/ |
| MongoDB | Database (local instance, database: TankFlowAi) | https://www.mongodb.com/ |
| PyMongo | MongoDB driver for Python | https://pymongo.readthedocs.io/ |
| OpenPyXL | Excel export | https://openpyxl.readthedocs.io/ |

## Documentation

| Topic | Link |
|-------|------|
| Streamlit Page & Navigation | https://docs.streamlit.io/develop/api-reference/navigation |
| Streamlit Data Editor | https://docs.streamlit.io/develop/api-reference/data/st.data_editor |
| Streamlit Session State | https://docs.streReferenceamlit.io/develop/concepts/architecture/session-state |
| Plotly Express | https://plotly.com/python/plotly-express/ |
| Plotly Gantt / Way-Time Diagrams | https://plotly.com/python/gantt/ |
| Pandas DataFrame | https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.html |
| MongoDB Manual | https://www.mongodb.com/docs/manual/ |
| PyMongo Collection Operations | https://pymongo.readthedocs.io/en/stable/api/pymongo/collection.html |

## Project Files

| File | Description |
|------|-------------|
| [app.py](app.py) | Entry point — Streamlit page config, navigation, seed default users |
| [index.py](index.py) | Alternative workspace router with navbar |
| [pages/01_Sign_In.py](pages/01_Sign_In.py) | Authentication page |
| [pages/02_Workspace.py](pages/02_Workspace.py) | Main workspace with 3 tabs |
| [pages/03_Admin_Panel.py](pages/03_Admin_Panel.py) | Admin panel — saved configs + user management |
| [configuration.py](configuration.py) | Configuration tab — edit wagon/station/crosstrolley data, run engine |
| [execution.py](execution.py) | Execution tab — view sequence, download CSV |
| [analysis.py](analysis.py) | Analysis tab — dip times, KPIs, charts, Excel report |
| [VAdvanced16.py](VAdvanced16.py) | Core scheduling engine — heuristic simulation |
| [shared_utils.py](shared_utils.py) | Shared utilities — session init, styling, data standardization |
| [mongo_db.py](mongo_db.py) | MongoDB CRUD layer |
| [saved_configs.py](saved_configs.py) | Standalone saved configs browser |
| [admin_panel.py](admin_panel.py) | Standalone admin panel |
| [SignUp.py](SignUp.py) | Standalone sign-up page |
| [tankflow_app.py](tankflow_app.py) | Older monolithic app |
| [v16_gui.py](v16_gui.py) | Older monolithic GUI |
| [whatdo.md](whatdo.md) | Role-based access documentation |
| [SEQUENCE_DIAGRAM.md](SEQUENCE_DIAGRAM.md) | Sequence diagrams for all flows |
| [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md) | MongoDB schema documentation |
| [PROJECT_REPORT.md](PROJECT_REPORT.md) | Comprehensive project report |
| [MANUAL.md](MANUAL.md) | User manual |
| [README.md](README.md) | Project overview |
