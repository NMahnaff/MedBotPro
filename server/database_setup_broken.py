"""
Complete Database Solution for MedBotPro
Handles both MongoDB Atlas and Local MongoDB with fallback
"""

import os
import pymongo
import sqlite3
import json
from datetime import datetime
from typing import Dict, List, Any, Optional

class DatabaseManager:
    """Unified database manager with multiple fallback options"""
    
    def __init__(self):
        self.db_type = None
        self.client = None
        self.db = None
        self.local_db = None
        self._initialize_database()
    
    def _initialize_database(self):
        """Try MongoDB Atlas first, then local MongoDB, then SQLite"""
        
        # Try 1: MongoDB Atlas with multiple connection strategies
        mongo_uri = os.getenv('MONGO_URI')
        if mongo_uri:
            strategies = [
                {"tls": True, "tlsAllowInvalidCertificates": True, "serverSelectionTimeoutMS": 5000},
                {"tls": False, "serverSelectionTimeoutMS": 5000},
                {"retryWrites": False, "w": 1, "serverSelectionTimeoutMS": 5000}
            ]
            
            for i, params in enumerate(strategies):
                try:
                    print(f"[DB] Trying MongoDB Atlas strategy {i+1}...")
                    client = pymongo.MongoClient(mongo_uri, **params)
                    client.server_info()  # Test connection
                    self.client = client
                    self.db = client.get_database()
                    self.db_type = "mongodb_atlas"
                    print(f"[OK] MongoDB Atlas connected successfully (strategy {i+1})")
                    return
                except Exception as e:
                    print(f"[WARN] MongoDB Atlas strategy {i+1} failed: {str(e)[:80]}")
                    continue
        
        # Try 2: Local MongoDB
        try:
            print("[DB] Trying local MongoDB...")
            client = pymongo.MongoClient('mongodb://localhost:27017', serverSelectionTimeoutMS=3000)
            client.server_info()
            self.client = client
            self.db = client.get_database('medbotpro_local')
            self.db_type = "mongodb_local"
            print("[OK] Local MongoDB connected successfully")
            return
        except Exception as e:
            print(f"[WARN] Local MongoDB failed: {str(e)[:60]}")
        
        # Try 3: SQLite as ultimate fallback
        try:
            print("[DB] Using SQLite as fallback...")
            self.local_db = sqlite3.connect('medbotpro_local.db', check_same_thread=False)
            self.local_db.row_factory = sqlite3.Row
            self._create_sqlite_tables()
            self.db_type = "sqlite"
            print("[OK] SQLite database initialized")
            return
        except Exception as e:
            print(f"[ERROR] SQLite failed: {e}")
            raise Exception("All database options failed")
    
    def _create_sqlite_tables(self):
        """Create SQLite tables for all collections"""
        tables = {
            'users': '''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    name TEXT NOT NULL,
                    created_at TEXT,
                    age INTEGER DEFAULT 0,
                    bloodType TEXT DEFAULT 'Not Set',
                    allergies TEXT DEFAULT '[]',
                    conditions TEXT DEFAULT '[]',
                    medications TEXT DEFAULT '[]'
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
                    image_data TEXT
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
                    upload_date TEXT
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
                    upload_date TEXT
                )
            ''',
            'support_messages': '''
                CREATE TABLE IF NOT EXISTS support_messages (
                    ticket_id TEXT PRIMARY KEY,
                    user_email TEXT,
                    message TEXT,
                    status TEXT DEFAULT 'open',
                    created_at TEXT,
                    admin_reply TEXT,
                    replied_at TEXT
                )
            '''
        }
        
        for table_name, sql in tables.items():
            try:
                self.local_db.execute(sql)
                self.local_db.commit()
                print(f"[DB] Created table: {table_name}")
            except Exception as e:
                print(f"[ERROR] Failed to create table {table_name}: {e}")
    
    def get_database(self):
        """Get the active database connection"""
        return self.db
    
    def is_connected(self):
        """Check if database is connected"""
        if self.db_type == "sqlite":
            return self.local_db is not None
        elif self.db_type in ["mongodb_atlas", "mongodb_local"]:
            try:
                if self.client:
                    self.client.server_info()
                    return True
            except:
                return False
        return False
    
    def get_collection(self, name: str):
        """Get collection/table from current database type"""
        if self.db_type == "sqlite":
            return SQLiteCollection(self.local_db, name)
        else:
            return self.db[name]
    
    def get_status(self):
        """Get database status information"""
        return {
            "type": self.db_type,
            "connected": self.is_connected(),
            "collections": self._get_collections_info()
        }
    
    def _get_collections_info(self):
        """Get information about collections/tables"""
        if self.db_type == "sqlite":
            cursor = self.local_db.execute("SELECT name FROM sqlite_master WHERE type='table'")
            return [{"name": row[0], "count": self._get_table_count(row[0])} for row in cursor.fetchall()]
        elif self.db_type in ["mongodb_atlas", "mongodb_local"]:
            try:
                return [{"name": name, "count": self.db[name].count_documents({}) 
                       for name in self.db.list_collection_names()}]
            except:
                return []
        return []
    
    def _get_table_count(self, table_name):
        """Get count of records in a SQLite table"""
        try:
            cursor = self.local_db.execute(f"SELECT COUNT(*) FROM {table_name}")
            return cursor.fetchone()[0]
        except:
            return 0

class SQLiteCollection:
    """SQLite collection wrapper to mimic MongoDB collection behavior"""
    
    def __init__(self, db, table_name):
        self.db = db
        self.table_name = table_name
    
    def find_one(self, query=None):
        """Find one document"""
        if query is None:
            query = {}
        
        sql = f"SELECT * FROM {self.table_name}"
        params = []
        
        if query:
            conditions = []
            for key, value in query.items():
                if key == "_id":
                    conditions.append("id = ?")
                    params.append(value)
                else:
                    conditions.append(f"{key} = ?")
                    params.append(value)
            
            if conditions:
                sql += " WHERE " + " AND ".join(conditions)
        
        sql += " LIMIT 1"
        
        cursor = self.db.execute(sql, params)
        row = cursor.fetchone()
        
        if row:
            result = dict(row)
            # Convert JSON strings back to objects
            for key in ['allergies', 'conditions', 'medications', 'structured_data']:
                if key in result and isinstance(result[key], str):
                    try:
                        result[key] = json.loads(result[key])
                    except:
                        pass
            return result
        return None
    
    def find(self, query=None, limit=None, sort=None):
        """Find multiple documents"""
        if query is None:
            query = {}
        
        sql = f"SELECT * FROM {self.table_name}"
        params = []
        
        if query:
            conditions = []
            for key, value in query.items():
                if key == "_id":
                    conditions.append("id = ?")
                    params.append(value)
                else:
                    conditions.append(f"{key} = ?")
                    params.append(value)
            
            if conditions:
                sql += " WHERE " + " AND ".join(conditions)
        
        if sort:
            sql += f" ORDER BY {sort[0]} {'DESC' if sort[1] == -1 else 'ASC'}"
        
        if limit:
            sql += f" LIMIT {limit}"
        
        cursor = self.db.execute(sql, params)
        rows = cursor.fetchall()
        
        results = []
        for row in rows:
            result = dict(row)
            # Convert JSON strings back to objects
            for key in ['allergies', 'conditions', 'medications', 'structured_data']:
                if key in result and isinstance(result[key], str):
                    try:
                        result[key] = json.loads(result[key])
                    except:
                        pass
            results.append(result)
        
        return results
    
    def insert_one(self, document):
        """Insert one document"""
        # Convert objects to JSON strings
        doc = document.copy()
        for key in ['allergies', 'conditions', 'medications', 'structured_data']:
            if key in doc and isinstance(doc[key], (list, dict)):
                doc[key] = json.dumps(doc[key])
        
        if 'id' not in doc:
            import uuid
            doc['id'] = str(uuid.uuid4())
        
        columns = list(doc.keys())
        placeholders = ', '.join(['?' for _ in columns])
        sql = f"INSERT INTO {self.table_name} ({', '.join(columns)}) VALUES ({placeholders})"
        
        self.db.execute(sql, list(doc.values()))
        self.db.commit()
        
        return {"inserted_id": doc['id']}
    
    def update_one(self, query, update):
        """Update one document"""
        set_clauses = []
        params = []
        
        for key, value in update.items():
            if key != '_id':
                if isinstance(value, (list, dict)):
                    value = json.dumps(value)
                set_clauses.append(f"{key} = ?")
                params.append(value)
        
        where_clauses = []
        for key, value in query.items():
            if key == "_id":
                where_clauses.append("id = ?")
            else:
                where_clauses.append(f"{key} = ?")
            params.append(value)
        
        sql = f"UPDATE {self.table_name} SET {', '.join(set_clauses)} WHERE {' AND '.join(where_clauses)}"
        
        self.db.execute(sql, params)
        self.db.commit()
        
        return {"modified_count": 1}
    
    def delete_one(self, query):
        """Delete one document"""
        where_clauses = []
        params = []
        
        for key, value in query.items():
            if key == "_id":
                where_clauses.append("id = ?")
            else:
                where_clauses.append(f"{key} = ?")
            params.append(value)
        
        sql = f"DELETE FROM {self.table_name} WHERE {' AND '.join(where_clauses)}"
        
        self.db.execute(sql, params)
        self.db.commit()
        
        return {"deleted_count": 1}
    
    def count_documents(self, query=None):
        """Count documents"""
        if query is None:
            query = {}
        
        sql = f"SELECT COUNT(*) FROM {self.table_name}"
        params = []
        
        if query:
            conditions = []
            for key, value in query.items():
                if key == "_id":
                    conditions.append("id = ?")
                    params.append(value)
                else:
                    conditions.append(f"{key} = ?")
                    params.append(value)
            
            if conditions:
                sql += " WHERE " + " AND ".join(conditions)
        
        cursor = self.db.execute(sql, params)
        return cursor.fetchone()[0]

# Global database instance
db_manager = DatabaseManager()
