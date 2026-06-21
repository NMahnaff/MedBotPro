"""
MedBotPro — MongoDB Index Setup Script
Run once after connecting to local MongoDB to create performance indexes.

Usage: python scripts/setup_mongodb_indexes.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pymongo

def setup_indexes():
    print("[Setup] Connecting to local MongoDB...")
    try:
        client = pymongo.MongoClient('mongodb://localhost:27017', serverSelectionTimeoutMS=5000)
        client.server_info()
        db = client['medbotpro']
        print("[OK] Connected to medbotpro database")
    except Exception as e:
        print(f"[ERROR] Cannot connect to local MongoDB: {e}")
        sys.exit(1)

    indexes = {
        'users': [
            pymongo.IndexModel([('email', pymongo.ASCENDING)], unique=True, name='email_unique'),
            pymongo.IndexModel([('created_at', pymongo.DESCENDING)], name='created_at_desc'),
            pymongo.IndexModel([('patient_id', pymongo.ASCENDING)], name='patient_id'),
        ],
        'chats': [
            pymongo.IndexModel([('userEmail', pymongo.ASCENDING)], name='userEmail'),
            pymongo.IndexModel([('session_id', pymongo.ASCENDING)], name='session_id'),
            pymongo.IndexModel([('timestamp', pymongo.DESCENDING)], name='timestamp_desc'),
        ],
        'lab_reports': [
            pymongo.IndexModel([('userEmail', pymongo.ASCENDING)], name='userEmail'),
            pymongo.IndexModel([('analyzed_at', pymongo.DESCENDING)], name='analyzed_at_desc'),
        ],
        'prescriptions': [
            pymongo.IndexModel([('userEmail', pymongo.ASCENDING)], name='userEmail'),
            pymongo.IndexModel([('analyzed_at', pymongo.DESCENDING)], name='analyzed_at_desc'),
        ],
        'support_requests': [
            pymongo.IndexModel([('email', pymongo.ASCENDING)], name='email'),
            pymongo.IndexModel([('status', pymongo.ASCENDING)], name='status'),
            pymongo.IndexModel([('submitted_at', pymongo.DESCENDING)], name='submitted_at_desc'),
        ],
        'vitals': [
            pymongo.IndexModel([('email', pymongo.ASCENDING)], unique=True, name='email_unique'),
        ],
    }

    for collection_name, index_list in indexes.items():
        try:
            collection = db[collection_name]
            result = collection.create_indexes(index_list)
            print(f"  [OK] {collection_name}: created {len(result)} index(es)")
        except Exception as e:
            print(f"  [WARN] {collection_name}: {e}")

    print("\n[Done] MongoDB indexes created successfully!")
    client.close()


if __name__ == '__main__':
    setup_indexes()
