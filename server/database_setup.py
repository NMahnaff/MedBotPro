"""
Complete Database Solution for MedBotPro
Primary:  Local MongoDB (mongodb://localhost:27017/medbotpro)
Fallback: SQLite (medbotpro_local.db)
"""

import os
import pymongo
import sqlite3
import json
from datetime import datetime
from typing import Dict, List, Any, Optional


class DatabaseManager:
    """Unified database manager — local MongoDB primary, SQLite fallback."""

    def __init__(self):
        self.db_type = None
        self.client = None
        self.db = None
        self.local_db = None
        self._initialize_database()

    def _initialize_database(self):
        """Try local MongoDB first, then SQLite as last resort."""

        # ── Primary: Local MongoDB ─────────────────────────────────────────────
        try:
            print("[DB] Connecting to local MongoDB (mongodb://localhost:27017)...")
            client = pymongo.MongoClient(
                'mongodb://localhost:27017',
                serverSelectionTimeoutMS=3000,
                connectTimeoutMS=3000,
                socketTimeoutMS=5000
            )
            client.server_info()          # raises if unreachable
            self.client = client
            self.db = client.get_database('medbotpro')
            self.db_type = "mongodb_local"
            print("[OK] Local MongoDB connected — database: medbotpro")
            return
        except Exception as e:
            print(f"[WARN] Local MongoDB unavailable: {str(e)[:100]}")

        # ── Fallback: SQLite ───────────────────────────────────────────────────
        try:
            print("[DB] Falling back to SQLite...")
            self.local_db = sqlite3.connect('medbotpro_local.db', check_same_thread=False)
            self.local_db.row_factory = sqlite3.Row
            self._create_sqlite_tables()
            self.db_type = "sqlite"
            print("[OK] SQLite database ready (medbotpro_local.db)")
            return
        except Exception as e:
            print(f"[ERROR] SQLite failed: {e}")
            raise Exception("All database options failed — cannot start server.")

    # ── SQLite schema ──────────────────────────────────────────────────────────

    def _create_sqlite_tables(self):
        """Create SQLite tables for all collections."""
        tables = {
            'users': '''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    name TEXT NOT NULL,
                    patient_id TEXT,
                    role TEXT DEFAULT 'user',
                    created_at TEXT,
                    age INTEGER DEFAULT 0,
                    blood_type TEXT DEFAULT 'Not Set',
                    bloodType TEXT DEFAULT 'Not Set',
                    allergies TEXT DEFAULT '[]',
                    conditions TEXT DEFAULT '[]',
                    medications TEXT DEFAULT '[]',
                    notifications TEXT DEFAULT '{}',
                    preferences TEXT DEFAULT '{}'
                )
            ''',
            'chats': '''
                CREATE TABLE IF NOT EXISTS chats (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    patientId TEXT,
                    userEmail TEXT,
                    user_message TEXT,
                    ai_response TEXT,
                    timestamp TEXT,
                    timestamp_str TEXT,
                    has_image INTEGER DEFAULT 0
                )
            ''',
            'lab_reports': '''
                CREATE TABLE IF NOT EXISTS lab_reports (
                    id TEXT PRIMARY KEY,
                    patientId TEXT,
                    userEmail TEXT,
                    filename TEXT,
                    extracted_text TEXT,
                    analysis TEXT,
                    analyzed_at TEXT
                )
            ''',
            'prescriptions': '''
                CREATE TABLE IF NOT EXISTS prescriptions (
                    id TEXT PRIMARY KEY,
                    patientId TEXT,
                    userEmail TEXT,
                    filename TEXT,
                    extracted_text TEXT,
                    structured_data TEXT,
                    analyzed_at TEXT
                )
            ''',
            'support_requests': '''
                CREATE TABLE IF NOT EXISTS support_requests (
                    id TEXT PRIMARY KEY,
                    name TEXT,
                    email TEXT,
                    subject TEXT,
                    message TEXT,
                    status TEXT DEFAULT 'open',
                    submitted_at TEXT,
                    admin_reply TEXT,
                    replied_at TEXT
                )
            ''',
            'vitals': '''
                CREATE TABLE IF NOT EXISTS vitals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT UNIQUE NOT NULL,
                    heart_rate INTEGER,
                    bp_systolic INTEGER,
                    bp_diastolic INTEGER,
                    temp_f REAL,
                    updated_at TEXT
                )
            '''
        }

        for table_name, sql in tables.items():
            try:
                self.local_db.execute(sql)
                self.local_db.commit()
            except Exception as e:
                print(f"[DB] Table {table_name} error: {e}")

    # ── Public API ─────────────────────────────────────────────────────────────

    def get_database(self):
        """Return the active database handle."""
        if self.db_type == "sqlite":
            return self          # SQLite: return self (has .users, .chats etc. via __getattr__)
        return self.db           # MongoDB: return the pymongo.Database object

    def __getattr__(self, name):
        """Allow db_manager.users, db_manager.chats etc. when SQLite is active."""
        if name.startswith('_') or name in ('db_type', 'client', 'db', 'local_db'):
            raise AttributeError(name)
        if self.db_type == "sqlite" and self.local_db is not None:
            return SQLiteCollection(self.local_db, name)
        raise AttributeError(f"No attribute '{name}' on DatabaseManager")

    def is_connected(self) -> bool:
        """Return True if the database is usable."""
        if self.db_type == "sqlite":
            return self.local_db is not None
        if self.db_type == "mongodb_local":
            try:
                self.client.server_info()
                return True
            except Exception:
                return False
        return False

    def get_db_info(self) -> dict:
        """Return structured info consumed by the health endpoint and Admin panel."""
        connected = self.is_connected()
        if self.db_type == "mongodb_local":
            return {
                "type": "mongodb_local",
                "name": "medbotpro",
                "label": "Local MongoDB",
                "connected": connected,
            }
        elif self.db_type == "sqlite":
            return {
                "type": "sqlite",
                "name": "medbotpro_local.db",
                "label": "SQLite (fallback)",
                "connected": connected,
            }
        return {"type": "none", "name": "N/A", "label": "No Database", "connected": False}

    def get_status(self) -> dict:
        """Legacy status method — kept for compatibility."""
        info = self.get_db_info()
        return {
            "type": info["type"],
            "connected": info["connected"],
            "collections": self._get_collections_info()
        }

    def _get_collections_info(self) -> list:
        if self.db_type == "sqlite" and self.local_db:
            try:
                cursor = self.local_db.execute("SELECT name FROM sqlite_master WHERE type='table'")
                result = []
                for row in cursor.fetchall():
                    tname = row[0]
                    try:
                        cnt = self.local_db.execute(f"SELECT COUNT(*) FROM {tname}").fetchone()[0]
                    except Exception:
                        cnt = 0
                    result.append({"name": tname, "count": cnt})
                return result
            except Exception:
                return []
        elif self.db_type == "mongodb_local":
            try:
                result = []
                for name in self.db.list_collection_names():
                    count = self.db[name].count_documents({})
                    result.append({"name": name, "count": count})
                return result
            except Exception:
                return []
        return []

    def list_collection_names(self):
        """Compatibility shim used by health_routes._try_db()."""
        if self.db_type == "mongodb_local":
            return self.db.list_collection_names()
        if self.db_type == "sqlite" and self.local_db:
            cursor = self.local_db.execute("SELECT name FROM sqlite_master WHERE type='table'")
            return [row[0] for row in cursor.fetchall()]
        return []


# ── SQLite Collection Wrapper ──────────────────────────────────────────────────

class SQLiteCollection:
    """Mimics a MongoDB collection using SQLite underneath."""

    def __init__(self, db: sqlite3.Connection, table_name: str):
        self._db = db
        self._table = table_name

    # ── Internal helpers ───────────────────────────────────────────────────────

    def _serialize(self, doc: dict) -> dict:
        """Convert Python lists/dicts to JSON strings for storage."""
        d = doc.copy()
        for key in ['allergies', 'conditions', 'medications', 'structured_data',
                    'notifications', 'preferences']:
            if key in d and isinstance(d[key], (list, dict)):
                d[key] = json.dumps(d[key])
        return d

    def _deserialize(self, row: dict) -> dict:
        """Convert JSON strings back to Python objects after retrieval."""
        for key in ['allergies', 'conditions', 'medications', 'structured_data',
                    'notifications', 'preferences']:
            if key in row and isinstance(row[key], str):
                try:
                    row[key] = json.loads(row[key])
                except Exception:
                    pass
        # Normalise _id
        if 'id' in row and '_id' not in row:
            row['_id'] = row['id']
        return row

    def _build_where(self, query: dict):
        """Build WHERE clause from a query dict."""
        if not query:
            return "", []
        clauses, params = [], []
        for key, value in query.items():
            col = 'id' if key == '_id' else key
            if isinstance(value, dict):
                # Support simple operators: $gt, $lt, $gte, $lte, $ne
                for op, v in value.items():
                    op_map = {'$gt': '>', '$lt': '<', '$gte': '>=', '$lte': '<=', '$ne': '!='}
                    sql_op = op_map.get(op, '=')
                    clauses.append(f"{col} {sql_op} ?")
                    params.append(v)
            else:
                clauses.append(f"{col} = ?")
                params.append(value)
        return " WHERE " + " AND ".join(clauses), params

    # ── CRUD ───────────────────────────────────────────────────────────────────

    def find_one(self, query: dict = None):
        where, params = self._build_where(query or {})
        try:
            cursor = self._db.execute(f"SELECT * FROM {self._table}{where} LIMIT 1", params)
            row = cursor.fetchone()
            return self._deserialize(dict(row)) if row else None
        except Exception as e:
            print(f"[SQLite find_one {self._table}] {e}")
            return None

    def find(self, query: dict = None, sort=None, limit: int = None):
        """Returns a list (not a cursor) — iterate normally."""
        where, params = self._build_where(query or {})
        sql = f"SELECT * FROM {self._table}{where}"
        if sort:
            # sort can be: ("field", 1/-1)  OR  [("field", 1/-1)]
            if isinstance(sort, tuple):
                sort = [sort]
            parts = []
            for field, direction in sort:
                col = 'id' if field == '_id' else field
                parts.append(f"{col} {'DESC' if direction == -1 else 'ASC'}")
            sql += " ORDER BY " + ", ".join(parts)
        if limit:
            sql += f" LIMIT {int(limit)}"
        try:
            cursor = self._db.execute(sql, params)
            return [self._deserialize(dict(row)) for row in cursor.fetchall()]
        except Exception as e:
            print(f"[SQLite find {self._table}] {e}")
            return []

    def insert_one(self, document: dict):
        import uuid
        doc = self._serialize(document)
        if 'id' not in doc:
            doc['id'] = str(uuid.uuid4())
        columns = list(doc.keys())
        placeholders = ', '.join(['?' for _ in columns])
        sql = f"INSERT OR IGNORE INTO {self._table} ({', '.join(columns)}) VALUES ({placeholders})"
        try:
            self._db.execute(sql, list(doc.values()))
            self._db.commit()
            return type('InsertResult', (), {'inserted_id': doc['id']})()
        except Exception as e:
            print(f"[SQLite insert_one {self._table}] {e}")
            return type('InsertResult', (), {'inserted_id': doc.get('id', '')})()

    def update_one(self, query: dict, update: dict, upsert: bool = False):
        # Handle MongoDB $set operator
        if '$set' in update:
            set_data = update['$set']
        else:
            set_data = {k: v for k, v in update.items() if not k.startswith('$')}

        set_data = self._serialize(set_data)
        set_clauses = [f"{k} = ?" for k in set_data.keys()]
        set_params = list(set_data.values())

        where, where_params = self._build_where(query)
        sql = f"UPDATE {self._table} SET {', '.join(set_clauses)}{where}"
        try:
            cursor = self._db.execute(sql, set_params + where_params)
            self._db.commit()
            if cursor.rowcount == 0 and upsert:
                merged = {**{k: v for k, v in query.items() if k != '_id'}, **set_data}
                self.insert_one(merged)
            return type('UpdateResult', (), {'modified_count': cursor.rowcount})()
        except Exception as e:
            print(f"[SQLite update_one {self._table}] {e}")
            return type('UpdateResult', (), {'modified_count': 0})()

    def delete_one(self, query: dict):
        where, params = self._build_where(query)
        try:
            cursor = self._db.execute(f"DELETE FROM {self._table}{where} LIMIT 1", params)
            self._db.commit()
            return type('DeleteResult', (), {'deleted_count': cursor.rowcount})()
        except Exception as e:
            print(f"[SQLite delete_one {self._table}] {e}")
            return type('DeleteResult', (), {'deleted_count': 0})()

    def delete_many(self, query: dict):
        where, params = self._build_where(query)
        try:
            cursor = self._db.execute(f"DELETE FROM {self._table}{where}", params)
            self._db.commit()
            return type('DeleteResult', (), {'deleted_count': cursor.rowcount})()
        except Exception as e:
            print(f"[SQLite delete_many {self._table}] {e}")
            return type('DeleteResult', (), {'deleted_count': 0})()

    def count_documents(self, query: dict = None) -> int:
        where, params = self._build_where(query or {})
        try:
            cursor = self._db.execute(f"SELECT COUNT(*) FROM {self._table}{where}", params)
            return cursor.fetchone()[0]
        except Exception as e:
            print(f"[SQLite count_documents {self._table}] {e}")
            return 0

    def sort(self, key, direction):
        """No-op shim — real sort happens in find(). Kept for API compat."""
        return self

    def limit(self, n):
        """No-op shim."""
        return self


# ── Global singleton ───────────────────────────────────────────────────────────
db_manager = DatabaseManager()
