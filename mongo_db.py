"""
mongo_db.py — MongoDB helper for TankFlow AI Scheduler
=======================================================
Database  : TankFlowAi
Collections:
    stationMaster     — station / tank configuration
    wagonMaster       — wagon configuration
    CrosstrollyMaster — crosstrolley configuration
    SequnceMaster     — generated sequence steps
    dipTimeMaster     — dip-time log for the sequence

All five collections share the same unique "config_name" key
so every document can be cross-referenced.

Setup (one-time):
    1. Download and install MongoDB Community Edition from https://www.mongodb.com/try/download/community
    2. Start mongod (it runs automatically as a Windows service after install)
    3. No extra configuration needed — this helper creates the DB and
       collections automatically on first use.
"""

import uuid
from pymongo import MongoClient, errors, ASCENDING
from datetime import datetime
import pandas as pd

# ─── Connection Settings ─────────────────────────────────────────────────────
MONGO_URI = "mongodb://localhost:27017"
DB_NAME = "TankFlowAi"  # database name

# Collection names (match user spec exactly)
COL_STATION = "stationMaster"
COL_WAGON = "wagonMaster"
COL_CROSS = "CrosstrollyMaster"
COL_SEQUENCE = "SequnceMaster"
COL_DIP = "dipTimeMaster"
COL_USER = "userMaster"


# ─── Internal helpers ─────────────────────────────────────────────────────────


def _get_db():
    """Return the TankFlowAi database (raises on connection failure)."""
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=4000)
    client.server_info()  # immediate connection check — raises if mongo is down
    db = client[DB_NAME]
    # Ensure unique index on config_name for each collection
    for col_name in [COL_STATION, COL_WAGON, COL_CROSS, COL_SEQUENCE, COL_DIP]:
        db[col_name].create_index(
            [("config_name", ASCENDING)], unique=True, background=True
        )
    db[COL_USER].create_index([("email", ASCENDING)], unique=True, background=True)
    return db


def _df_to_records(df: pd.DataFrame) -> list:
    """Convert a DataFrame to a JSON-safe list of dicts (NaN → None)."""
    if df is None or df.empty:
        return []
    return df.where(pd.notnull(df), None).to_dict("records")


def _records_to_df(records: list) -> pd.DataFrame:
    """Rebuild a DataFrame from saved records."""
    if not records:
        return pd.DataFrame()
    return pd.DataFrame(records)


# ─── Public API ──────────────────────────────────────────────────────────────


def save_all(
    config_name: str,
    tanks_df: pd.DataFrame,
    wagon_df: pd.DataFrame,
    crosstrolly_df: pd.DataFrame,
    sequence_df: pd.DataFrame = None,
    dip_df: pd.DataFrame = None,
    created_by: str = None,
) -> dict:
    """
    Save (or overwrite) all tables for a given config_name into TankFlowAi.

    Each collection stores ONE document per config_name.
    Existing documents are replaced (upsert).

    Returns:
        {"ok": True}  on success
        {"ok": False, "error": "<message>"}  on failure
    """
    if not config_name or not config_name.strip():
        return {"ok": False, "error": "Configuration name cannot be empty."}

    name = config_name.strip()
    uid = str(uuid.uuid4())
    ts = datetime.utcnow().isoformat()

    saves = {
        COL_STATION: {
            "uuid": uid,
            "config_name": name,
            "saved_at": ts,
            "created_by": created_by,
            "isDeleted": False,
            "data": _df_to_records(tanks_df),
        },
        COL_WAGON: {
            "uuid": uid,
            "config_name": name,
            "saved_at": ts,
            "created_by": created_by,
            "isDeleted": False,
            "data": _df_to_records(wagon_df),
        },
        COL_CROSS: {
            "uuid": uid,
            "config_name": name,
            "saved_at": ts,
            "created_by": created_by,
            "isDeleted": False,
            "data": _df_to_records(crosstrolly_df),
        },
        COL_SEQUENCE: {
            "uuid": uid,
            "config_name": name,
            "saved_at": ts,
            "created_by": created_by,
            "isDeleted": False,
            "data": _df_to_records(sequence_df),
        },
        COL_DIP: {
            "uuid": uid,
            "config_name": name,
            "saved_at": ts,
            "created_by": created_by,
            "isDeleted": False,
            "data": _df_to_records(dip_df),
        },
    }

    try:
        db = _get_db()
        for col_name, doc in saves.items():
            db[col_name].replace_one(
                {"config_name": name},
                doc,
                upsert=True,
            )
        return {"ok": True}
    except errors.ServerSelectionTimeoutError:
        return {
            "ok": False,
            "error": (
                "⚠️ Cannot connect to MongoDB.\n"
                "Make sure MongoDB is installed and running on localhost:27017.\n"
                "Download: https://www.mongodb.com/try/download/community"
            ),
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}


def load_config(config_name: str) -> dict:
    """
    Load all tables for a given config_name from TankFlowAi.

    Returns on success:
        {
          "ok":             True,
          "tanks_df":       pd.DataFrame,
          "wagon_df":       pd.DataFrame,
          "crosstrolly_df": pd.DataFrame,
          "sequence_df":    pd.DataFrame | None,
          "dip_df":         pd.DataFrame | None,
          "saved_at":       str,
        }
    Returns on failure:
        {"ok": False, "error": "<message>"}
    """
    try:
        name = config_name.strip()
        db = _get_db()

        def _fetch(col_name):
            doc = db[col_name].find_one({"config_name": name}, {"_id": 0})
            return doc

        station_doc = _fetch(COL_STATION)
        wagon_doc = _fetch(COL_WAGON)
        cross_doc = _fetch(COL_CROSS)
        seq_doc = _fetch(COL_SEQUENCE)
        dip_doc = _fetch(COL_DIP)

        if station_doc is None and wagon_doc is None:
            return {
                "ok": False,
                "error": f"No configuration named '{name}' found in TankFlowAi.",
            }

        if (station_doc or {}).get("isDeleted", False):
            return {"ok": False, "error": f"Configuration '{name}' has been deleted."}

        return {
            "ok": True,
            "tanks_df": _records_to_df(
                station_doc.get("data", []) if station_doc else []
            ),
            "wagon_df": _records_to_df(wagon_doc.get("data", []) if wagon_doc else []),
            "crosstrolly_df": _records_to_df(
                cross_doc.get("data", []) if cross_doc else []
            ),
            "sequence_df": _records_to_df(seq_doc.get("data", [])) if seq_doc else None,
            "dip_df": _records_to_df(dip_doc.get("data", [])) if dip_doc else None,
            "saved_at": (station_doc or {}).get("saved_at", ""),
        }
    except errors.ServerSelectionTimeoutError:
        return {
            "ok": False,
            "error": (
                "⚠️ Cannot connect to MongoDB.\n"
                "Make sure MongoDB is installed and running on localhost:27017."
            ),
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}


def list_configs() -> dict:
    """
    Return all saved config names with their timestamps (from stationMaster).

    Returns:
        {"ok": True,  "configs": [{"config_name": .., "saved_at": ..}, ...]}
        {"ok": False, "error": "<message>"}
    """
    try:
        db = _get_db()
        docs = list(
            db[COL_STATION]
            .find(
                {"isDeleted": {"$ne": True}},
                {"_id": 0, "config_name": 1, "saved_at": 1},
            )
            .sort("saved_at", -1)
        )
        return {"ok": True, "configs": docs}
    except errors.ServerSelectionTimeoutError:
        return {
            "ok": False,
            "error": "⚠️ Cannot connect to MongoDB. Is it running on localhost:27017?",
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}


def delete_config(config_name: str) -> dict:
    """Soft-delete: sets isDeleted=True across all 5 collections (data is preserved in DB)."""
    try:
        name = config_name.strip()
        db = _get_db()
        for col_name in [COL_STATION, COL_WAGON, COL_CROSS, COL_SEQUENCE, COL_DIP]:
            db[col_name].update_one(
                {"config_name": name},
                {"$set": {"isDeleted": True}},
            )
        return {"ok": True}
    except errors.ServerSelectionTimeoutError:
        return {
            "ok": False,
            "error": "⚠️ Cannot connect to MongoDB. Is it running on localhost:27017?",
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}


# ─── userMaster CRUD ─────────────────────────────────────────────────────────


def save_user(
    name: str, email: str, number: str, role: str, password: str, isActive: bool = True
) -> dict:
    """
    Create or update a user in userMaster (upsert by email).
    If password is None/empty and user exists, keeps the existing password.
    """
    if not email or not email.strip():
        return {"ok": False, "error": "Email cannot be empty."}
    email = email.strip().lower()
    ts = datetime.utcnow().isoformat()
    try:
        db = _get_db()
        existing = db[COL_USER].find_one({"email": email})
        final_password = (
            password if password else (existing.get("password", "") if existing else "")
        )
        doc = {
            "email": email,
            "name": name.strip(),
            "number": number.strip(),
            "role": role.strip(),
            "password": final_password,
            "isActive": isActive,
            "saved_at": existing.get("saved_at", ts) if existing else ts,
            "updated_at": ts,
        }
        if existing:
            db[COL_USER].replace_one({"email": email}, doc)
        else:
            db[COL_USER].insert_one(doc)
        return {"ok": True}
    except errors.ServerSelectionTimeoutError:
        return {"ok": False, "error": "⚠️ Cannot connect to MongoDB."}
    except errors.DuplicateKeyError:
        return {"ok": False, "error": f"User with email '{email}' already exists."}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def list_users() -> dict:
    """
    Return all users from userMaster.
    Returns: {"ok": True, "users": [dict, ...]}
    """
    try:
        db = _get_db()
        users = list(
            db[COL_USER]
            .find(
                {},
                {
                    "_id": 0,
                    "email": 1,
                    "name": 1,
                    "number": 1,
                    "role": 1,
                    "password": 1,
                    "isActive": 1,
                    "saved_at": 1,
                },
            )
            .sort("saved_at", -1)
        )
        return {"ok": True, "users": users}
    except errors.ServerSelectionTimeoutError:
        return {"ok": False, "error": "⚠️ Cannot connect to MongoDB."}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def delete_user(email: str) -> dict:
    """
    Soft-delete: sets isActive=False for the given email.
    """
    try:
        email = email.strip().lower()
        db = _get_db()
        result = db[COL_USER].update_one(
            {"email": email},
            {"$set": {"isActive": False, "updated_at": datetime.utcnow().isoformat()}},
        )
        if result.matched_count == 0:
            return {"ok": False, "error": f"No user found with email '{email}'."}
        return {"ok": True}
    except errors.ServerSelectionTimeoutError:
        return {"ok": False, "error": "⚠️ Cannot connect to MongoDB."}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def seed_default_users() -> dict:
    """
    Create default admin + engineer users if they don't already exist.
    Runs once at app startup.
    """
    defaults = [
        {
            "name": "Admin",
            "email": "admin@gmail.com",
            "number": "1234567890",
            "role": "Admin",
            "password": "admin@123",
            "isActive": True,
        },
        {
            "name": "User",
            "email": "user@gmail.com",
            "number": "1234567890",
            "role": "Engineer",
            "password": "user@123",
            "isActive": True,
        },
    ]
    try:
        db = _get_db()
        created = []
        for u in defaults:
            existing = db[COL_USER].find_one({"email": u["email"].lower()})
            if not existing:
                u["email"] = u["email"].lower()
                u["saved_at"] = datetime.utcnow().isoformat()
                u["updated_at"] = u["saved_at"]
                db[COL_USER].insert_one(u)
                created.append(u["email"])
        if created:
            return {"ok": True, "created": created}
        return {"ok": True, "created": []}
    except errors.ServerSelectionTimeoutError:
        return {"ok": False, "error": "MongoDB not available"}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def authenticate_user(email: str, password: str) -> dict:
    """
    Authenticate a user against userMaster collection.

    Returns on success:
        {"ok": True, "user": {"name": ..., "email": ..., "role": ..., ...}}
    Returns on failure:
        {"ok": False, "error": "..."}
    """
    if not email or not email.strip():
        return {"ok": False, "error": "Email cannot be empty."}
    if not password:
        return {"ok": False, "error": "Password cannot be empty."}

    email = email.strip().lower()
    try:
        db = _get_db()
        user = db[COL_USER].find_one({"email": email}, {"_id": 0})
        if not user:
            return {"ok": False, "error": "No account found with that email."}
        if not user.get("isActive", True):
            return {
                "ok": False,
                "error": "Account is deactivated. Please contact an administrator.",
            }
        if user["password"] != password:
            return {"ok": False, "error": "Incorrect password. Please try again."}
        user.pop("password", None)
        return {"ok": True, "user": user}
    except errors.ServerSelectionTimeoutError:
        return {
            "ok": False,
            "error": "⚠️ Cannot connect to MongoDB. Is it running on localhost:27017?",
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}
