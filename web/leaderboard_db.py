"""
web/leaderboard_db.py - Unified Leaderboard Storage
===================================================
Supports MongoDB (via pymongo) if available, with an automatic, zero-config
embedded SQLite fallback (races_leaderboard.db).

Guarantees 100% offline operation on event day:
- Persists all-day race results (Driver name, car, total laps, race finish time, best lap)
- High-precision sorting (down to the millisecond)
- Real-time search by driver name
- Total participant counts & statistics
"""

import os
import time
import json
import sqlite3
from pathlib import Path
from datetime import datetime

DB_DIR = Path(__file__).resolve().parent
SQLITE_PATH = DB_DIR / "races_leaderboard.db"
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB_NAME = "smashkarts"
MONGO_COLLECTION = "leaderboard"

# Check if pymongo is installed and MongoDB is accessible
HAS_MONGO = False
mongo_col = None

try:
    import pymongo
    client = pymongo.MongoClient(MONGO_URI, serverSelectionTimeoutMS=1500)
    # Check if server responds
    client.admin.command('ping')
    mongo_db = client[MONGO_DB_NAME]
    mongo_col = mongo_db[MONGO_COLLECTION]
    HAS_MONGO = True
    print(f"[Leaderboard DB] Connected to MongoDB at {MONGO_URI} ({MONGO_DB_NAME}.{MONGO_COLLECTION})")
except Exception:
    HAS_MONGO = False
    print(f"[Leaderboard DB] MongoDB not connected. Falling back to embedded SQLite ({SQLITE_PATH.name}) - 100% offline & zero config.")

def format_time_ms(seconds):
    """Formats float seconds into mm:ss.ms (e.g. 74.325 -> 01:14.325)"""
    if seconds is None or seconds <= 0:
        return "--:--.---"
    m = int(seconds // 60)
    s = seconds % 60
    return f"{m:02d}:{s:06.3f}"

def parse_time_input(val):
    """Parses float seconds or mm:ss.ms string into float seconds."""
    if val is None or val == "":
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    val_str = str(val).strip()
    if ":" in val_str:
        parts = val_str.split(":")
        try:
            if len(parts) == 2:
                return float(parts[0]) * 60.0 + float(parts[1])
            elif len(parts) == 3:
                return float(parts[0]) * 3600.0 + float(parts[1]) * 60.0 + float(parts[2])
        except ValueError:
            return 0.0
    try:
        return float(val_str)
    except ValueError:
        return 0.0

class SQLiteLeaderboard:
    def __init__(self, path=SQLITE_PATH):
        self.path = path
        self._init_db()

    def _get_conn(self):
        conn = sqlite3.connect(self.path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        return conn

    def _init_db(self):
        with self._get_conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS all_day_leaderboard (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    player_name TEXT NOT NULL,
                    car_name TEXT NOT NULL,
                    car_color TEXT,
                    target_laps INTEGER NOT NULL,
                    total_time_sec REAL NOT NULL,
                    total_time_str TEXT NOT NULL,
                    best_lap_sec REAL,
                    best_lap_str TEXT,
                    timestamp REAL NOT NULL,
                    date_str TEXT NOT NULL
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_time ON all_day_leaderboard(target_laps, total_time_sec);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_player ON all_day_leaderboard(player_name);")

    def add_entry(self, player_name, car_name, car_color, target_laps, total_time_sec, best_lap_sec=None):
        now = time.time()
        date_str = datetime.fromtimestamp(now).strftime("%Y-%m-%d %H:%M:%S")
        tot_sec = parse_time_input(total_time_sec)
        best_sec = parse_time_input(best_lap_sec) if best_lap_sec is not None and str(best_lap_sec).strip() != "" else None
        tot_str = format_time_ms(tot_sec)
        best_str = format_time_ms(best_sec) if best_sec else tot_str

        with self._get_conn() as conn:
            cur = conn.execute("""
                INSERT INTO all_day_leaderboard (
                    player_name, car_name, car_color, target_laps,
                    total_time_sec, total_time_str, best_lap_sec, best_lap_str,
                    timestamp, date_str
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                player_name.strip() or "Anonymous Driver",
                car_name,
                car_color,
                int(target_laps),
                float(tot_sec),
                tot_str,
                float(best_sec) if best_sec else None,
                best_str,
                now,
                date_str
            ))
            new_id = cur.lastrowid

        return self.get_entry_by_id(new_id)

    def update_entry(self, entry_id, player_name, car_name, car_color, target_laps, total_time_sec, best_lap_sec=None):
        tot_sec = parse_time_input(total_time_sec)
        best_sec = parse_time_input(best_lap_sec) if best_lap_sec is not None and str(best_lap_sec).strip() != "" else None
        tot_str = format_time_ms(tot_sec)
        best_str = format_time_ms(best_sec) if best_sec else tot_str

        with self._get_conn() as conn:
            conn.execute("""
                UPDATE all_day_leaderboard
                SET player_name = ?, car_name = ?, car_color = ?, target_laps = ?,
                    total_time_sec = ?, total_time_str = ?, best_lap_sec = ?, best_lap_str = ?
                WHERE id = ?
            """, (
                player_name.strip() or "Anonymous Driver",
                car_name,
                car_color,
                int(target_laps),
                float(tot_sec),
                tot_str,
                float(best_sec) if best_sec else None,
                best_str,
                int(entry_id)
            ))
        return self.get_entry_by_id(entry_id)

    def delete_entry(self, entry_id):
        with self._get_conn() as conn:
            conn.execute("DELETE FROM all_day_leaderboard WHERE id = ?", (int(entry_id),))
        return {"status": "deleted", "id": int(entry_id)}

    def get_entry_by_id(self, entry_id):
        with self._get_conn() as conn:
            row = conn.execute("SELECT * FROM all_day_leaderboard WHERE id = ?", (entry_id,)).fetchone()
            return dict(row) if row else None

    def get_leaderboard(self, search_query=None, target_laps=None):
        query = "SELECT * FROM all_day_leaderboard WHERE 1=1"
        params = []

        if target_laps and int(target_laps) > 0:
            query += " AND target_laps = ?"
            params.append(int(target_laps))

        if search_query and search_query.strip():
            query += " AND player_name LIKE ?"
            params.append(f"%{search_query.strip()}%")

        # Sort primarily by fastest total time, secondarily by best single lap
        query += " ORDER BY total_time_sec ASC, best_lap_sec ASC"

        with self._get_conn() as conn:
            rows = conn.execute(query, params).fetchall()

        results = []
        for rank, r in enumerate(rows, start=1):
            d = dict(r)
            d["rank"] = rank
            results.append(d)
        return results

    def get_stats(self):
        with self._get_conn() as conn:
            total_racers = conn.execute("SELECT COUNT(*) FROM all_day_leaderboard").fetchone()[0]
            fastest_race = conn.execute("SELECT player_name, total_time_str, total_time_sec FROM all_day_leaderboard ORDER BY total_time_sec ASC LIMIT 1").fetchone()
            fastest_lap = conn.execute("SELECT player_name, best_lap_str, best_lap_sec FROM all_day_leaderboard WHERE best_lap_sec IS NOT NULL ORDER BY best_lap_sec ASC LIMIT 1").fetchone()

        return {
            "total_racers": total_racers,
            "fastest_race": dict(fastest_race) if fastest_race else None,
            "fastest_lap": dict(fastest_lap) if fastest_lap else None,
            "db_backend": "MongoDB" if HAS_MONGO else "SQLite (Embedded Zero-Config)"
        }

    def clear_all(self):
        with self._get_conn() as conn:
            conn.execute("DELETE FROM all_day_leaderboard")
        return {"status": "cleared"}


class MongoLeaderboard:
    def __init__(self, col=mongo_col):
        self.col = col

    def add_entry(self, player_name, car_name, car_color, target_laps, total_time_sec, best_lap_sec=None):
        now = time.time()
        date_str = datetime.fromtimestamp(now).strftime("%Y-%m-%d %H:%M:%S")
        tot_sec = parse_time_input(total_time_sec)
        best_sec = parse_time_input(best_lap_sec) if best_lap_sec is not None and str(best_lap_sec).strip() != "" else None
        tot_str = format_time_ms(tot_sec)
        best_str = format_time_ms(best_sec) if best_sec else tot_str

        doc = {
            "player_name": player_name.strip() or "Anonymous Driver",
            "car_name": car_name,
            "car_color": car_color,
            "target_laps": int(target_laps),
            "total_time_sec": float(tot_sec),
            "total_time_str": tot_str,
            "best_lap_sec": float(best_sec) if best_sec else None,
            "best_lap_str": best_str,
            "timestamp": now,
            "date_str": date_str
        }
        res = self.col.insert_one(doc)
        doc["id"] = str(res.inserted_id)
        if "_id" in doc: del doc["_id"]
        return doc

    def update_entry(self, entry_id, player_name, car_name, car_color, target_laps, total_time_sec, best_lap_sec=None):
        from bson import ObjectId
        tot_sec = parse_time_input(total_time_sec)
        best_sec = parse_time_input(best_lap_sec) if best_lap_sec is not None and str(best_lap_sec).strip() != "" else None
        tot_str = format_time_ms(tot_sec)
        best_str = format_time_ms(best_sec) if best_sec else tot_str

        update_fields = {
            "player_name": player_name.strip() or "Anonymous Driver",
            "car_name": car_name,
            "car_color": car_color,
            "target_laps": int(target_laps),
            "total_time_sec": float(tot_sec),
            "total_time_str": tot_str,
            "best_lap_sec": float(best_sec) if best_sec else None,
            "best_lap_str": best_str,
        }
        self.col.update_one({"_id": ObjectId(entry_id)}, {"$set": update_fields})
        doc = self.col.find_one({"_id": ObjectId(entry_id)})
        if doc:
            doc["id"] = str(doc["_id"])
            del doc["_id"]
        return doc

    def delete_entry(self, entry_id):
        from bson import ObjectId
        self.col.delete_one({"_id": ObjectId(entry_id)})
        return {"status": "deleted", "id": str(entry_id)}

    def get_leaderboard(self, search_query=None, target_laps=None):
        filt = {}
        if target_laps and int(target_laps) > 0:
            filt["target_laps"] = int(target_laps)
        if search_query and search_query.strip():
            filt["player_name"] = {"$regex": search_query.strip(), "$options": "i"}

        docs = list(self.col.find(filt).sort([("total_time_sec", 1), ("best_lap_sec", 1)]))
        for rank, d in enumerate(docs, start=1):
            d["id"] = str(d["_id"])
            del d["_id"]
            d["rank"] = rank
        return docs

    def get_stats(self):
        total_racers = self.col.count_documents({})
        fastest_race = self.col.find_one(sort=[("total_time_sec", 1)])
        fastest_lap = self.col.find_one({"best_lap_sec": {"$ne": None}}, sort=[("best_lap_sec", 1)])

        def clean(d):
            if not d: return None
            d["id"] = str(d["_id"])
            del d["_id"]
            return d

        return {
            "total_racers": total_racers,
            "fastest_race": clean(fastest_race),
            "fastest_lap": clean(fastest_lap),
            "db_backend": "MongoDB"
        }

    def clear_all(self):
        self.col.delete_many({})
        return {"status": "cleared"}

# Unified Storage Interface
if HAS_MONGO:
    db = MongoLeaderboard()
else:
    db = SQLiteLeaderboard()

