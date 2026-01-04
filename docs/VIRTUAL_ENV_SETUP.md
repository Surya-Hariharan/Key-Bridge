# 🐍 KeyBridge Virtual Environment Setup

<div align="center">

```ascii
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║          🌟 COMPLETE ENVIRONMENT SETUP GUIDE 🌟              ║
║                                                               ║
║      Python | Node.js | PostgreSQL | Development Tools        ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
```

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue?style=for-the-badge&logo=python)](https://python.org)
[![Node](https://img.shields.io/badge/Node.js-18%2B-green?style=for-the-badge&logo=node.js)](https://nodejs.org)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-blue?style=for-the-badge&logo=postgresql)](https://postgresql.org)

</div>

---

## 📋 Table of Contents

1. [Prerequisites](#-prerequisites)
2. [Backend Setup (Python)](#-backend-setup-python)
3. [Frontend Setup (Node.js)](#-frontend-setup-nodejs)
4. [Database Setup (PostgreSQL)](#-database-setup-postgresql)
5. [Environment Configuration](#-environment-configuration)
6. [Running the Application](#-running-the-application)
7. [Troubleshooting](#-troubleshooting)

---

## ✅ Prerequisites

### System Requirements

```
Operating System:  Windows 10/11, macOS 11+, or Linux
RAM:              Minimum 4GB (8GB recommended)
Disk Space:       500MB free space
Internet:         Required for package downloads
```

### Required Software

| Software | Minimum Version | Download Link |
|----------|----------------|---------------|
| Python | 3.11+ | [python.org](https://www.python.org/downloads/) |
| Node.js | 18+ | [nodejs.org](https://nodejs.org/) |
| PostgreSQL | 16+ | [postgresql.org](https://www.postgresql.org/download/) |
| Git | 2.30+ | [git-scm.com](https://git-scm.com/) |

---

## 🐍 Backend Setup (Python)

### Step 1: Clone Repository

```bash
# Clone the repository
git clone https://github.com/yourusername/keybridge.git
cd keybridge
```

### Step 2: Create Virtual Environment

#### 🪟 **Windows**

```powershell
# Create virtual environment
python -m venv venv

# Activate virtual environment
.\venv\Scripts\activate

# Verify activation (you should see (venv) in prompt)
which python
```

#### 🍎 **macOS/Linux**

```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Verify activation
which python
```

**Expected Output:**
```
(venv) C:\Users\YourName\keybridge\venv\Scripts\python.exe  # Windows
(venv) /home/username/keybridge/venv/bin/python             # Linux/Mac
```

### Step 3: Upgrade pip & Install Dependencies

```bash
# Upgrade pip to latest version
python -m pip install --upgrade pip

# Install all dependencies
pip install -r requirements.txt
```

**Dependencies Installed:**
```
✅ Flask 3.0.0                    # Web framework
✅ psycopg2-binary 2.9.9          # PostgreSQL driver
✅ cryptography 41.0.7            # Cryptographic operations
✅ argon2-cffi 23.1.0             # Password hashing
✅ PyJWT 2.8.0                    # JWT authentication
✅ Flask-CORS 4.0.0               # CORS handling
✅ Flask-Limiter 3.5.0            # Rate limiting
✅ structlog 23.2.0               # Structured logging
✅ python-dotenv 1.0.0            # Environment variables
```

### Step 4: Verify Installation

```bash
# Verify Python version
python --version
# Output: Python 3.11.x or higher

# Verify Flask installation
python -c "import flask; print(flask.__version__)"
# Output: 3.0.0

# List all installed packages
pip list
```

### Step 5: Deactivate Virtual Environment (when done)

```bash
deactivate
```

---

## ⚛️ Frontend Setup (Node.js)

### Step 1: Navigate to Frontend Directory

```bash
cd frontend
```

### Step 2: Install Node.js Dependencies

```bash
# Install all dependencies from package.json
npm install

# Or use Yarn (if preferred)
yarn install
```

**Dependencies Installed:**
```
✅ react ^18.2.0                  # UI library
✅ react-dom ^18.2.0              # React DOM rendering
✅ react-router-dom ^6.20.0       # Routing
✅ framer-motion ^10.16.0         # Animations
✅ zustand ^4.4.7                 # State management
✅ axios ^1.6.0                   # HTTP client
✅ tailwindcss ^3.4.0             # CSS framework
✅ vite ^5.0.0                    # Build tool
```

### Step 3: Verify Installation

```bash
# Check Node version
node --version
# Output: v18.x.x or higher

# Check npm version
npm --version
# Output: 9.x.x or higher

# List installed packages
npm list --depth=0
```

---

## 🗄️ Database Setup (PostgreSQL)

### Step 1: Install PostgreSQL

#### 🪟 **Windows**

1. Download installer from [postgresql.org](https://www.postgresql.org/download/windows/)
2. Run installer and follow wizard
3. **Important:** Remember the password you set for `postgres` user
4. Default port: `5432`

#### 🍎 **macOS**

```bash
# Using Homebrew
brew install postgresql@16

# Start PostgreSQL service
brew services start postgresql@16
```

#### 🐧 **Linux (Ubuntu/Debian)**

```bash
# Update package list
sudo apt update

# Install PostgreSQL
sudo apt install postgresql postgresql-contrib

# Start PostgreSQL service
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

### Step 2: Create Database

#### 🪟 **Windows (PowerShell)**

```powershell
# Open SQL Shell (psql)
psql -U postgres

# Once in psql, create database
CREATE DATABASE keybridge_db;

# Create user (optional, for better security)
CREATE USER keybridge_user WITH PASSWORD 'your_secure_password';
GRANT ALL PRIVILEGES ON DATABASE keybridge_db TO keybridge_user;

# Exit psql
\q
```

#### 🍎 **macOS/Linux**

```bash
# Switch to postgres user
sudo -u postgres psql

# Create database
CREATE DATABASE keybridge_db;

# Create user
CREATE USER keybridge_user WITH PASSWORD 'your_secure_password';
GRANT ALL PRIVILEGES ON DATABASE keybridge_db TO keybridge_user;

# Exit
\q
```

### Step 3: Initialize Database Schema

```bash
# Navigate to project root
cd /path/to/keybridge

# Run database initialization script
# Windows PowerShell:
.\scripts\setup_database.ps1

# macOS/Linux:
bash scripts/setup_database.sh
```

**Or manually run SQL files:**

```bash
# Connect to database
psql -U postgres -d keybridge_db

# Run schema files in order
\i sql/schema/01_initialize_database.sql
\i sql/schema/02_create_core_tables.sql
\i sql/schema/03_create_session_tables.sql
\i sql/schema/04_create_audit_tables.sql
\i sql/schema/05_create_indexes.sql
\i sql/schema/06_create_functions.sql
\i sql/schema/07_create_triggers.sql
\i sql/schema/08_create_views.sql
\i sql/schema/09_insert_seed_data.sql
\i sql/schema/10_acid_compliance.sql

# Verify tables created
\dt
```

### Step 4: Verify Database

```sql
-- Connect to database
psql -U postgres -d keybridge_db

-- List all tables
\dt

-- Check table structure
\d users
\d sessions
\d files

-- Verify seed data
SELECT * FROM users WHERE is_admin = true;

-- Exit
\q
```

---

## ⚙️ Environment Configuration

### Step 1: Create Environment Files

#### **Backend (.env)**

```bash
# Navigate to project root
cd /path/to/keybridge

# Windows
copy config\dev.env .env

# macOS/Linux
cp config/dev.env .env
```

Edit `.env` file:

```env
# Application Settings
APP_ENV=development
DEBUG=True
SECRET_KEY=your-super-secret-key-change-this-in-production

# Database Configuration
DB_HOST=localhost
DB_PORT=5432
DB_NAME=keybridge_db
DB_USER=postgres
DB_PASSWORD=your_postgres_password

# Database URL (Alternative format)
DATABASE_URL=postgresql://postgres:your_password@localhost:5432/keybridge_db

# JWT Configuration
JWT_SECRET=your-jwt-secret-key-change-this
JWT_EXPIRY_HOURS=24

# Email Configuration (SMTP)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-specific-password
SMTP_FROM=noreply@keybridge.app

# CORS Settings
ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

# File Upload Settings
MAX_FILE_SIZE=104857600  # 100MB in bytes
UPLOAD_FOLDER=data/encrypted_messages

# Rate Limiting
RATE_LIMIT_ENABLED=True
RATE_LIMIT_GLOBAL=1000 per hour

# Logging
LOG_LEVEL=DEBUG
LOG_FILE=logs/app.log
```

#### **Frontend (.env)**

```bash
# Navigate to frontend directory
cd frontend

# Create .env file
touch .env  # macOS/Linux
New-Item .env  # Windows PowerShell
```

Edit `frontend/.env`:

```env
# API Configuration
VITE_API_URL=http://localhost:5000

# Application Settings
VITE_APP_NAME=KeyBridge
VITE_MAX_FILE_SIZE=104857600  # 100MB

# Feature Flags
VITE_ENABLE_ANALYTICS=false
VITE_ENABLE_DEBUG=true
```

### Step 2: Create Required Directories

```bash
# Navigate to project root
cd /path/to/keybridge

# Create data directories
mkdir -p data/encrypted_messages
mkdir -p data/tokens
mkdir -p logs

# Windows PowerShell:
New-Item -ItemType Directory -Force -Path data\encrypted_messages
New-Item -ItemType Directory -Force -Path data\tokens
New-Item -ItemType Directory -Force -Path logs
```

### Step 3: Configure Gmail SMTP (if using Gmail)

1. **Enable 2-Factor Authentication** on your Google account
2. Go to [App Passwords](https://myaccount.google.com/apppasswords)
3. Generate new app password for "Mail"
4. Copy the 16-character password
5. Paste into `SMTP_PASSWORD` in `.env`

---

## 🚀 Running the Application

### Development Mode (Full Stack)

#### Terminal 1: Backend

```bash
# Activate virtual environment
# Windows:
.\venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Navigate to project root
cd /path/to/keybridge

# Run Flask development server
python -m app.main

# Or use Flask CLI:
flask --app app.main run --debug
```

**Expected Output:**
```
 * Serving Flask app 'app.main'
 * Debug mode: on
WARNING: This is a development server.
 * Running on http://127.0.0.1:5000
Press CTRL+C to quit
```

#### Terminal 2: Frontend

```bash
# Navigate to frontend directory
cd frontend

# Start Vite development server
npm run dev

# Or with Yarn:
yarn dev
```

**Expected Output:**
```
  VITE v5.0.0  ready in 500 ms

  ➜  Local:   http://localhost:5173/
  ➜  Network: use --host to expose
  ➜  press h + enter to show help
```

### Access Application

- **Frontend:** http://localhost:5173
- **Backend API:** http://localhost:5000
- **Admin Dashboard:** http://localhost:5173/admin

---

## 🔧 Development Tools

### Recommended VS Code Extensions

```json
{
  "recommendations": [
    "ms-python.python",              // Python IntelliSense
    "dbaeumer.vscode-eslint",        // ESLint
    "esbenp.prettier-vscode",        // Prettier
    "bradlc.vscode-tailwindcss",     // Tailwind IntelliSense
    "ms-vscode.vscode-typescript-next", // TypeScript
    "cweijan.vscode-postgresql-client2"  // PostgreSQL Client
  ]
}
```

### Optional: Install Development Tools

```bash
# Python linting & formatting
pip install black flake8 pylint

# Frontend linting
cd frontend
npm install -D eslint prettier eslint-plugin-react
```

---

## 🐛 Troubleshooting

### Common Issues & Solutions

#### 🔴 **Issue: `ModuleNotFoundError: No module named 'flask'`**

**Solution:**
```bash
# Make sure virtual environment is activated
# You should see (venv) in your prompt

# Reinstall dependencies
pip install -r requirements.txt
```

---

#### 🔴 **Issue: `psycopg2.OperationalError: could not connect to server`**

**Solution:**
```bash
# Check if PostgreSQL is running
# Windows:
pg_ctl status

# macOS:
brew services list

# Linux:
sudo systemctl status postgresql

# If not running, start it:
# Windows:
pg_ctl start

# macOS:
brew services start postgresql

# Linux:
sudo systemctl start postgresql
```

---

#### 🔴 **Issue: `Error: listen EADDRINUSE: address already in use :::5173`**

**Solution:**
```bash
# Port 5173 is already in use

# Find process using port (Windows):
netstat -ano | findstr :5173

# Kill process:
taskkill /PID <PID> /F

# macOS/Linux:
lsof -ti:5173 | xargs kill -9
```

---

#### 🔴 **Issue: `npm ERR! code ERESOLVE`**

**Solution:**
```bash
# Clear npm cache
npm cache clean --force

# Delete node_modules and package-lock.json
rm -rf node_modules package-lock.json  # macOS/Linux
Remove-Item -Recurse -Force node_modules, package-lock.json  # Windows

# Reinstall
npm install
```

---

#### 🔴 **Issue: `CORS error` in browser console**

**Solution:**

1. Check `ALLOWED_ORIGINS` in backend `.env`:
```env
ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

2. Restart Flask backend

---

#### 🔴 **Issue: Database migration fails**

**Solution:**
```bash
# Drop and recreate database
psql -U postgres

DROP DATABASE keybridge_db;
CREATE DATABASE keybridge_db;
\q

# Re-run schema initialization
cd sql/schema
psql -U postgres -d keybridge_db -f REBUILD_DATABASE.sql
```

---

## 📊 Verification Checklist

Use this checklist to verify your setup:

```
✅ Python 3.11+ installed
✅ Virtual environment created and activated
✅ All Python dependencies installed (pip list)
✅ Node.js 18+ installed
✅ All npm packages installed (npm list --depth=0)
✅ PostgreSQL 16+ installed and running
✅ Database 'keybridge_db' created
✅ All schema files executed successfully
✅ .env files created (backend and frontend)
✅ Required directories created (data/, logs/)
✅ Flask backend running on port 5000
✅ Vite frontend running on port 5173
✅ Can access http://localhost:5173
✅ Can register/login to application
```

---

## 🎓 Quick Start Commands

### Start Development

```bash
# 1. Activate Python virtual environment
source venv/bin/activate  # macOS/Linux
.\venv\Scripts\activate   # Windows

# 2. Start backend (Terminal 1)
python -m app.main

# 3. Start frontend (Terminal 2)
cd frontend && npm run dev
```

### Stop Development

```bash
# Press Ctrl+C in both terminals
# Deactivate virtual environment
deactivate
```

### Reset Everything

```bash
# Drop database
psql -U postgres -c "DROP DATABASE keybridge_db;"

# Recreate database
psql -U postgres -c "CREATE DATABASE keybridge_db;"

# Re-run schemas
cd sql/schema && psql -U postgres -d keybridge_db -f REBUILD_DATABASE.sql

# Clear Python cache
find . -type d -name "__pycache__" -exec rm -r {} +  # macOS/Linux
Get-ChildItem -Recurse -Filter "__pycache__" | Remove-Item -Recurse -Force  # Windows

# Reinstall Python dependencies
pip install -r requirements.txt --force-reinstall

# Reinstall Node dependencies
cd frontend && rm -rf node_modules && npm install
```

---

## 🔗 Additional Resources

- 📖 [Python Virtual Environments](https://docs.python.org/3/tutorial/venv.html)
- 📖 [Node.js Package Management](https://docs.npmjs.com/)
- 📖 [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- 📖 [Flask Quickstart](https://flask.palletsprojects.com/quickstart/)
- 📖 [Vite Guide](https://vitejs.dev/guide/)

---

<div align="center">

**🎉 Setup Complete!**

Your development environment is ready for KeyBridge development!

**Next Step:** Check [PROJECT_OVERVIEW.md](./PROJECT_OVERVIEW.md) for architecture details

</div>
