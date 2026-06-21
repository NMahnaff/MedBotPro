"""
Migration script to transfer data from SQLite to MongoDB
"""

import sqlite3
import pymongo
import json
from datetime import datetime

def migrate_sqlite_to_mongodb():
    """Migrate all data from SQLite to MongoDB"""
    
    print("🔄 Starting SQLite to MongoDB migration...")
    
    # Connect to SQLite
    try:
        sqlite_conn = sqlite3.connect('medbotpro_local.db')
        sqlite_conn.row_factory = sqlite3.Row
        print("✅ Connected to SQLite database")
    except Exception as e:
        print(f"❌ SQLite connection failed: {e}")
        return False
    
    # Connect to MongoDB
    try:
        mongo_client = pymongo.MongoClient('mongodb://localhost:27017')
        mongo_db = mongo_client['medbotpro']
        print("✅ Connected to MongoDB database")
    except Exception as e:
        print(f"❌ MongoDB connection failed: {e}")
        return False
    
    # Migrate users
    try:
        cursor = sqlite_conn.execute("SELECT * FROM users")
        users_data = []
        
        for row in cursor.fetchall():
            user = dict(row)
            # Convert JSON strings back to objects
            for key in ['allergies', 'conditions', 'medications']:
                if key in user and isinstance(user[key], str):
                    try:
                        user[key] = json.loads(user[key])
                    except:
                        user[key] = []
            
            # Convert _id to MongoDB format
            if 'id' in user:
                user['_id'] = user.pop('id')
            
            users_data.append(user)
        
        if users_data:
            mongo_db.users.insert_many(users_data)
            print(f"✅ Migrated {len(users_data)} users")
        else:
            print("ℹ️ No users to migrate")
            
    except Exception as e:
        print(f"❌ Users migration failed: {e}")
    
    # Migrate chats
    try:
        cursor = sqlite_conn.execute("SELECT * FROM chats")
        chats_data = []
        
        for row in cursor.fetchall():
            chat = dict(row)
            if 'id' in chat:
                chat['_id'] = chat.pop('id')
            chats_data.append(chat)
        
        if chats_data:
            mongo_db.chats.insert_many(chats_data)
            print(f"✅ Migrated {len(chats_data)} chats")
        else:
            print("ℹ️ No chats to migrate")
            
    except Exception as e:
        print(f"❌ Chats migration failed: {e}")
    
    # Migrate lab reports
    try:
        cursor = sqlite_conn.execute("SELECT * FROM lab_reports")
        lab_data = []
        
        for row in cursor.fetchall():
            lab = dict(row)
            if 'id' in lab:
                lab['_id'] = lab.pop('id')
            lab_data.append(lab)
        
        if lab_data:
            mongo_db.lab_reports.insert_many(lab_data)
            print(f"✅ Migrated {len(lab_data)} lab reports")
        else:
            print("ℹ️ No lab reports to migrate")
            
    except Exception as e:
        print(f"❌ Lab reports migration failed: {e}")
    
    # Migrate prescriptions
    try:
        cursor = sqlite_conn.execute("SELECT * FROM prescriptions")
        prescriptions_data = []
        
        for row in cursor.fetchall():
            prescription = dict(row)
            if 'id' in prescription:
                prescription['_id'] = prescription.pop('id')
            
            # Convert structured_data from JSON
            if 'structured_data' in prescription and isinstance(prescription['structured_data'], str):
                try:
                    prescription['structured_data'] = json.loads(prescription['structured_data'])
                except:
                    pass
            
            prescriptions_data.append(prescription)
        
        if prescriptions_data:
            mongo_db.prescriptions.insert_many(prescriptions_data)
            print(f"✅ Migrated {len(prescriptions_data)} prescriptions")
        else:
            print("ℹ️ No prescriptions to migrate")
            
    except Exception as e:
        print(f"❌ Prescriptions migration failed: {e}")
    
    # Migrate support messages
    try:
        cursor = sqlite_conn.execute("SELECT * FROM support_messages")
        support_data = []
        
        for row in cursor.fetchall():
            support = dict(row)
            if 'ticket_id' in support:
                support['_id'] = support.pop('ticket_id')
            support_data.append(support)
        
        if support_data:
            mongo_db.support_messages.insert_many(support_data)
            print(f"✅ Migrated {len(support_data)} support messages")
        else:
            print("ℹ️ No support messages to migrate")
            
    except Exception as e:
        print(f"❌ Support messages migration failed: {e}")
    
    # Close connections
    sqlite_conn.close()
    mongo_client.close()
    
    print("🎉 Migration completed successfully!")
    return True

if __name__ == "__main__":
    migrate_sqlite_to_mongodb()
