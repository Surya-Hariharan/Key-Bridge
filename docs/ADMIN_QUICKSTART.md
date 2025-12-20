# Admin Dashboard Quick Start

## Create Admin User

```bash
cd scripts
python create_admin_user.py
```

**Default Login:**
- Email: `admin@keybridge.com`
- Password: `Admin@123`

## Features

✅ **Dashboard Summary** - User/session statistics at a glance  
✅ **User Management** - View, sort, and filter all users  
✅ **Session Monitoring** - Track all file transfers with status filters  
✅ **Security Insights** - MITM attack detection with 30-day trends  
✅ **Data Purge** - Delete all users/sessions (triple-confirm safety)

## Access

1. Login with admin credentials
2. Auto-redirect to `/admin`
3. Navbar shows "Admin Dashboard" instead of regular user options
4. Admins **cannot** create sessions (monitoring only)

## Security Score

- **EXCELLENT (100)**: ≥95% success rate
- **GOOD (85)**: ≥85% success rate
- **MODERATE (70)**: ≥70% success rate
- **NEEDS_ATTENTION (50)**: <70% success rate

## MITM Detection

Failed/expired sessions = Potential man-in-the-middle attacks  
Real-time graph shows 30-day attack trends

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/admin/dashboard/summary` | GET | Dashboard stats |
| `/admin/users` | GET | All users with filters |
| `/admin/sessions` | GET | All sessions with filters |
| `/admin/security/insights` | GET | Security metrics + MITM trends |
| `/admin/purge?confirm=DELETE_ALL_DATA` | DELETE | Purge all data |

## Filters

**Users:**
- Sort: Default, Top File Senders, First Created, Last Login
- Limit: 10, 25, 50, 100

**Sessions:**
- Status: All, In Progress, Completed, Failed/MITM
- Limit: 20, 50, 100

## Tech Stack

**Backend:**
- Flask routes with `@admin_only` decorator
- PostgreSQL queries with JOINs for statistics
- AdminService with 30-day MITM trend analysis

**Frontend:**
- React + Recharts for graphs (Line, Area, Pie)
- AdminRoute protection component
- Glass-morphism design with purple/pink gradients

## Documentation

Full documentation: `docs/ADMIN_DASHBOARD.md`
