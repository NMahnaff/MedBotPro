# 📚 Complete MongoDB Database Access Guide for MedBotPro

## 🗄️ Database Overview

Your MedBotPro application uses **MongoDB Community Server 7.0.9** as the primary database.

### **Database Details**
- **Type**: NoSQL Document Database
- **Version**: 7.0.9 Community Edition
- **Location**: Local on your machine
- **Port**: 27017 (default)
- **Database Name**: `medbotpro`
- **Connection String**: `mongodb://localhost:27017`

## 🛠️ Access Methods

### Method 1: MongoDB Compass (Recommended - GUI)

MongoDB Compass is the easiest way to access your database visually:

1. **Open MongoDB Compass**:
   - Search for "MongoDB Compass" in Start Menu
   - Path: `C:\Program Files\MongoDB\Compass\MongoDBCompass.exe`

2. **Connect to Database**:
   - Connection String: `mongodb://localhost:27017`
   - Click "Connect"
   - You'll see the `medbotpro` database

3. **Explore Collections**:
   - Click on `medbotpro` database
   - View collections: `users`, `chats`, `lab_reports`, `prescriptions`, `support_messages`

4. **View Data**:
   - Click any collection to see documents
   - Use filters to search data
   - Edit documents directly
   - Export data to JSON/CSV

### Method 2: Python Scripts (Programmatic Access)

You can access the database using Python scripts:

```python
import pymongo

# Connect to MongoDB
client = pymongo.MongoClient('mongodb://localhost:27017')
db = client['medbotpro']

# View all collections
collections = db.list_collection_names()
print("Collections:", collections)

# Access specific collection
users = db.users
chats = db.chats

# Query data
all_users = list(users.find())
all_chats = list(chats.find())

print(f"Found {len(all_users)} users and {len(all_chats)} chats")
```

### Method 3: Web Access (MedBotPro Admin Panel)

Access through your application's admin panel:

1. **URL**: http://localhost:5173/admin
2. **Admin Key**: `medbot-admin-2026`
3. **Features**:
   - View user statistics
   - Monitor chat activity
   - Manage support tickets
   - Export data

## 📊 Database Schema

### Collections Overview

#### **users** Collection
```javascript
{
  "_id": ObjectId("..."),
  "email": "user@example.com",
  "password": "hashed_password",
  "name": "User Name",
  "created_at": "2026-05-12T...",
  "age": 25,
  "bloodType": "O+",
  "allergies": ["peanuts", "dairy"],
  "conditions": ["asthma"],
  "medications": ["inhaler"],
  "notifications": {
    "email_alerts": true,
    "sms_alerts": false,
    "app_reminders": true
  },
  "preferences": {
    "theme": "light",
    "language": "English"
  },
  "role": "user"
}
```

#### **chats** Collection
```javascript
{
  "_id": ObjectId("..."),
  "session_id": "uuid-string",
  "patientId": "E123456",
  "userEmail": "user@example.com",
  "user_message": "I have a headache",
  "ai_response": "Medical advice here...",
  "timestamp": ISODate("2026-05-12T..."),
  "timestamp_str": "2026-05-12 20:30:00",
  "has_image": false
}
```

#### **lab_reports** Collection
```javascript
{
  "_id": ObjectId("..."),
  "patientId": "E123456",
  "userEmail": "user@example.com",
  "filename": "blood_test.pdf",
  "extracted_text": "Lab results text...",
  "analysis": "AI analysis of lab results...",
  "upload_date": ISODate("2026-05-12T...")
}
```

#### **prescriptions** Collection
```javascript
{
  "_id": ObjectId("..."),
  "patientId": "E123456",
  "userEmail": "user@example.com",
  "filename": "prescription.jpg",
  "extracted_text": "Prescription text...",
  "structured_data": {
    "reminders": [
      {
        "med": "Amoxicillin 500mg",
        "instruction": "Take twice daily with food",
        "icon": "💊",
        "frequency": "2x daily",
        "duration": "7 days"
      }
    ]
  },
  "upload_date": ISODate("2026-05-12T...")
}
```

#### **support_messages** Collection
```javascript
{
  "_id": ObjectId("..."),
  "ticket_id": "uuid-string",
  "user_email": "user@example.com",
  "message": "I need help with...",
  "status": "open",
  "created_at": ISODate("2026-05-12T..."),
  "admin_reply": "Admin response here...",
  "replied_at": ISODate("2026-05-12T...")
}
```

## 🔍 Common Database Operations

### **Query Examples**

```python
# Find all users
users = db.users.find({})

# Find user by email
user = db.users.find_one({"email": "user@example.com"})

# Find recent chats
recent_chats = db.chats.find().sort("timestamp", -1).limit(10)

# Find chats by user
user_chats = db.chats.find({"userEmail": "user@example.com"})

# Search chat messages
medical_chats = db.chats.find({"$text": {"$search": "headache"}})
```

### **Update Examples**

```python
# Update user profile
db.users.update_one(
    {"email": "user@example.com"},
    {"$set": {"age": 30, "bloodType": "A+"}}
)

# Add allergy to user
db.users.update_one(
    {"email": "user@example.com"},
    {"$push": {"allergies": "new_allergy"}}
)
```

### **Delete Examples**

```python
# Delete user
db.users.delete_one({"email": "user@example.com"})

# Delete old chats
db.chats.delete_many({"timestamp": {"$lt": ISODate("2025-01-01")}})
```

## 📱 Real-Time Monitoring

### **Check Database Status**
```python
# Server info
client.server_info()

# Database stats
db.command("dbstats")

# Collection stats
db.users.stats()
```

### **Monitor Connections**
```python
# Current operations
db.current_op()

# Server status
db.command("serverStatus")
```

## 🔧 Database Management

### **Backup Database**
```python
# Export all data
import subprocess
subprocess.run([
    "mongodump",
    "--db", "medbotpro",
    "--out", "backup_folder"
])
```

### **Restore Database**
```python
# Restore from backup
subprocess.run([
    "mongorestore",
    "--db", "medbotpro",
    "backup_folder/medbotpro"
])
```

### **Create Indexes**
```python
# Create indexes for better performance
db.users.create_index("email", unique=True)
db.chats.create_index("userEmail")
db.chats.create_index("timestamp")
db.chats.create_index([("userEmail", 1), ("timestamp", -1)])
```

## 🚨 Troubleshooting

### **Common Issues**

1. **Connection Refused**:
   - Ensure MongoDB service is running
   - Check if port 27017 is available
   - Restart MongoDB service if needed

2. **Authentication Errors**:
   - Local MongoDB typically has no authentication
   - Check if you're using correct connection string

3. **Database Not Found**:
   - Database is created automatically on first use
   - Check if you're connecting to correct database name

### **Service Management**

```powershell
# Check MongoDB service status
Get-Service MongoDB

# Start MongoDB service
Start-Service MongoDB

# Stop MongoDB service
Stop-Service MongoDB

# Restart MongoDB service
Restart-Service MongoDB
```

## 📊 Data Export Options

### **Export to JSON**
```python
import json

# Export all users
users = list(db.users.find({}))
with open('users_backup.json', 'w') as f:
    json.dump(users, f, default=str)
```

### **Export to CSV**
```python
import pandas as pd

# Export users to CSV
users = list(db.users.find({}, {"password": 0}))  # Exclude password
df = pd.DataFrame(users)
df.to_csv('users_backup.csv', index=False)
```

## 🎯 Best Practices

1. **Regular Backups**: Backup database weekly
2. **Index Optimization**: Create indexes for frequently queried fields
3. **Data Validation**: Validate data before insertion
4. **Security**: Keep sensitive data encrypted
5. **Monitoring**: Monitor database performance regularly

## 📞 Support Resources

- **MongoDB Documentation**: https://docs.mongodb.com/
- **MongoDB Compass Guide**: https://docs.mongodb.com/compass/
- **Python PyMongo Docs**: https://pymongo.readthedocs.io/

---

**This guide covers everything you need to access and manage your MedBotPro MongoDB database effectively!**
