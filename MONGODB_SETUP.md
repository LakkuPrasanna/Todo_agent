# 🍃 MongoDB Installation Guide

## MongoDB Setup for Agentic To-Do Assistant

Since the application now uses **MongoDB as the primary database**, you need to install and configure MongoDB.

## 🚀 Installation Options

### Option 1: MongoDB Community Server (Local)

#### Windows:
1. **Download MongoDB Community Server**:
   - Go to [MongoDB Download Center](https://www.mongodb.com/try/download/community)
   - Download Windows installer (.msi)

2. **Install MongoDB**:
   - Run the installer
   - Choose "Complete" installation
   - Install MongoDB as a Windows Service

3. **Start MongoDB**:
   ```cmd
   # MongoDB should start automatically as a service
   # Or start manually:
   net start MongoDB
   ```

#### macOS:
```bash
# Using Homebrew
brew tap mongodb/brew
brew install mongodb-community
brew services start mongodb/brew/mongodb-community
```

#### Linux (Ubuntu/Debian):
```bash
# Import MongoDB public key
wget -qO - https://www.mongodb.org/static/pgp/server-6.0.asc | sudo apt-key add -

# Add MongoDB repository
echo "deb [ arch=amd64,arm64 ] https://repo.mongodb.org/apt/ubuntu focal/mongodb-org/6.0 multiverse" | sudo tee /etc/apt/sources.list.d/mongodb-org-6.0.list

# Install MongoDB
sudo apt-get update
sudo apt-get install -y mongodb-org

# Start MongoDB
sudo systemctl start mongod
sudo systemctl enable mongod
```

### Option 2: MongoDB Atlas (Cloud)

1. **Sign up for MongoDB Atlas**:
   - Go to [MongoDB Atlas](https://www.mongodb.com/cloud/atlas)
   - Create a free account

2. **Create a cluster**:
   - Choose "Free" tier (M0)
   - Select your region
   - Create cluster

3. **Get connection string**:
   - Click "Connect" on your cluster
   - Choose "Connect your application"
   - Copy the connection string

4. **Update .env file**:
   ```env
   MONGODB_URI=mongodb+srv://username:password@cluster.mongodb.net/todo_assistant
   MONGODB_DATABASE=todo_assistant
   ```

## 🔧 Configuration

### Local MongoDB Setup:
1. **Default connection** (no changes needed):
   ```env
   MONGODB_URI=mongodb://localhost:27017/todo_assistant
   MONGODB_DATABASE=todo_assistant
   ```

2. **With authentication** (if enabled):
   ```env
   MONGODB_URI=mongodb://username:password@localhost:27017/todo_assistant
   MONGODB_DATABASE=todo_assistant
   ```

### MongoDB Atlas Setup:
```env
MONGODB_URI=mongodb+srv://username:password@cluster.mongodb.net/todo_assistant
MONGODB_DATABASE=todo_assistant
```

## ✅ Verification

Test your MongoDB connection:

```python
# Test script
import pymongo

try:
    client = pymongo.MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=5000)
    client.admin.command('ping')
    print("✅ MongoDB connection successful!")
except Exception as e:
    print(f"❌ MongoDB connection failed: {e}")
```

Or run the setup script:
```bash
python setup.py
```

## 🐛 Troubleshooting

### Common Issues:

1. **"Connection refused"**:
   - Ensure MongoDB is running
   - Check if port 27017 is available
   - Verify MongoDB service status

2. **"Authentication failed"**:
   - Check username/password in connection string
   - Ensure user has proper permissions

3. **"Network timeout"**:
   - Check firewall settings
   - Verify network connectivity
   - For Atlas: check IP whitelist

### MongoDB Commands:

```bash
# Check MongoDB status
sudo systemctl status mongod

# Start MongoDB
sudo systemctl start mongod

# Stop MongoDB
sudo systemctl stop mongod

# Restart MongoDB
sudo systemctl restart mongod

# View MongoDB logs
sudo tail -f /var/log/mongodb/mongod.log
```

## 📊 Database Collections

Once the app runs, MongoDB will create these collections:

- `todo_app_task` - Main task data
- `todo_app_taskreminder` - Reminder history
- `auth_user` - User accounts
- `task_analytics` - Analytics data
- `user_preferences` - User settings

## 🎯 Next Steps

1. **Install MongoDB** using one of the options above
2. **Update .env file** with your MongoDB connection string
3. **Run setup script**: `python setup.py`
4. **Start the application**: `python start_app.py`

---

**MongoDB is now your primary database! 🍃**
