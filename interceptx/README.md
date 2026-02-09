# InterceptX

Passive Session Monitoring API for KeyBridge

## Features

- 🔒 JWT-based authentication
- 📊 Real-time session monitoring
- 🎯 Timing analysis and anomaly detection
- 🔍 Fingerprint verification
- 📈 Verdict engine (OK/SUSPICIOUS/COMPROMISED)
- 🗄️ PostgreSQL database with audit logging

## Quick Start

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -r requirements.txt
python scripts/initialize_database.py
python main.py
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

## Default Credentials

- **Username**: surya
- **Password**: surya

## API Documentation

Visit `http://localhost:8001/docs` for interactive API documentation.

## Tech Stack

- **Backend**: FastAPI, SQLAlchemy, PostgreSQL
- **Frontend**: React, Vite, Tailwind CSS
- **Auth**: JWT tokens with bcrypt password hashing
