# Admin Dashboard Documentation

## Overview

The Key-Bridge Admin Dashboard provides comprehensive system monitoring, user management, session tracking, and security insights for administrators.

## Features

### 1. Dashboard Summary
- **Total Users**: Number of registered users (excluding admins)
- **Active Users**: Currently active users
- **Total Sessions**: All file transfer sessions
- **Active Sessions**: Currently in-progress sessions
- **Failed Sessions**: Potential MITM attacks
- **Total Files**: Encrypted files in the system

### 2. User Management Table
**Features:**
- View all non-admin users with detailed statistics
- Sort users by:
  - Default (newest first)
  - Top file senders (most files uploaded)
  - First account created (oldest first)
  - Last login (most recent)
- Display limits: 10, 25, 50, 100 users
- Refresh button for real-time updates

**Displayed Information:**
- Email address
- Name (if set)
- Role (NORMAL_USER, PREMIUM, etc.)
- Account status (Active/Inactive)
- Number of files uploaded
- Total sessions (sent + received)
- Account creation date
- Last login timestamp

### 3. Session Transactions Table
**Features:**
- View all file transfer sessions across the platform
- Filter sessions by status:
  - All Sessions
  - In Progress (PENDING + ACTIVE)
  - Completed
  - Failed/MITM (FAILED + EXPIRED)
- Display limits: 20, 50, 100 sessions
- Refresh button for real-time updates

**Displayed Information:**
- Session ID (shortened)
- Sender details (email + name)
- Receiver details (email + name)
- Status badge (color-coded)
- File name and size
- Download count / max downloads
- Creation timestamp
- Completion timestamp

### 4. Security Insights

#### Security Score (0-100)
- **EXCELLENT (100)**: Success rate ≥ 95%
- **GOOD (85)**: Success rate ≥ 85%
- **MODERATE (70)**: Success rate ≥ 70%
- **NEEDS_ATTENTION (50)**: Success rate < 70%

#### Session Statistics Pie Chart
- Visual breakdown of:
  - Successful sessions (green)
  - Failed sessions (red)
  - In-progress sessions (blue)

#### MITM Attack Trends Graph
- **30-day trend line** showing failed/expired sessions
- Failed sessions are treated as potential MITM attacks
- Area chart with red gradient
- Total attacks counter
- Date-based X-axis for tracking patterns

**Security Assumptions:**
- Failed sessions = Potential man-in-the-middle attacks
- Expired sessions = Possible tampering attempts
- Success rate indicates overall system security

### 5. Purge All Data (DANGEROUS)
**Function:** Delete all non-admin users and all sessions permanently

**Safety Measures:**
- Triple confirmation required:
  1. Initial warning dialog
  2. Secondary confirmation dialog
  3. Manual typing of "DELETE" in capital letters
- Cannot be undone
- Admins are preserved
- All related data cascades (files, keys, audit logs)

**What Gets Deleted:**
- All sessions (PENDING, ACTIVE, COMPLETED, FAILED)
- All encrypted files
- All key fragments
- All OOB deliveries
- All DH keys
- All VRH records
- All non-admin users

## Access Control

### Admin Authentication
- Only users with `role = 'ADMIN'` can access `/admin`
- Automatic redirect on login:
  - Admin users → `/admin`
  - Normal users → `/dashboard`
- AdminRoute component enforces protection
- Unauthorized access redirects to `/dashboard` with error toast

### Navbar Updates
- **Admin users see:**
  - Features
  - How it Works
  - Admin Dashboard
  - Profile
- **Normal users see:**
  - Features
  - How it Works
  - Dashboard
  - Sessions
  - Profile

### Session Creation Restriction
- Admins **cannot** create sessions
- "New Session" and "Join Session" buttons hidden for admins
- Dashboard shows: "Admin access: Use Admin Dashboard for full controls"

## API Endpoints

### GET /admin/dashboard/summary
Returns summary statistics for dashboard cards.

**Response:**
```json
{
  "total_users": 150,
  "active_users": 120,
  "total_sessions": 500,
  "active_sessions": 45,
  "failed_sessions": 12,
  "total_files": 300
}
```

### GET /admin/users?sort_by=&limit=
Get all users with filtering and statistics.

**Query Parameters:**
- `sort_by`: `files_sent`, `created_at`, `last_login`
- `limit`: Maximum number of users (integer)

**Response:**
```json
{
  "users": [
    {
      "id": "uuid",
      "email": "user@example.com",
      "name": "John Doe",
      "role": "NORMAL_USER",
      "is_active": true,
      "created_at": "2025-01-01T00:00:00Z",
      "last_login_at": "2025-01-15T12:00:00Z",
      "sessions_sent": 5,
      "sessions_received": 3,
      "files_uploaded": 8
    }
  ],
  "count": 150
}
```

### GET /admin/sessions?status=&limit=
Get all sessions with filtering.

**Query Parameters:**
- `status`: `IN_PROGRESS`, `COMPLETED`, `FAILED`
- `limit`: Maximum number of sessions (integer)

**Response:**
```json
{
  "sessions": [
    {
      "session_id": "uuid",
      "sender_id": "uuid",
      "receiver_id": "uuid",
      "status": "COMPLETED",
      "file_name": "document.pdf",
      "file_size": 1048576,
      "created_at": "2025-01-10T00:00:00Z",
      "completed_at": "2025-01-10T01:00:00Z",
      "download_count": 1,
      "max_downloads": 3,
      "sender_email": "sender@example.com",
      "sender_name": "Alice",
      "receiver_email": "receiver@example.com",
      "receiver_name": "Bob"
    }
  ],
  "count": 500
}
```

### GET /admin/security/insights
Get security insights and MITM attack trends.

**Response:**
```json
{
  "session_stats": {
    "successful": 450,
    "failed": 12,
    "in_progress": 38,
    "total": 500,
    "success_rate": 90.0,
    "failure_rate": 2.4
  },
  "mitm_trend": [
    { "date": "2025-01-01", "attacks": 2 },
    { "date": "2025-01-02", "attacks": 1 }
  ],
  "security_score": 85,
  "security_level": "GOOD",
  "total_potential_attacks": 12,
  "recent_security_events": [
    { "action": "SESSION_FAILED", "count": 5 },
    { "action": "LOGIN_FAILED", "count": 3 }
  ]
}
```

### DELETE /admin/purge?confirm=DELETE_ALL_DATA
Delete all non-admin users and sessions.

**Query Parameters:**
- `confirm`: Must be exactly `DELETE_ALL_DATA`

**Response:**
```json
{
  "message": "All users and sessions have been deleted",
  "warning": "This action cannot be undone"
}
```

## Setup Instructions

### 1. Create Admin User
Run the script to create your first admin:

```bash
cd scripts
python create_admin_user.py
```

**Default credentials:**
- Email: `admin@keybridge.com`
- Password: `Admin@123`

Or provide custom credentials when prompted.

### 2. Login as Admin
1. Go to `/login`
2. Enter admin credentials
3. You'll be automatically redirected to `/admin`

### 3. Access Admin Dashboard
- URL: `http://localhost:3000/admin`
- Protected route - requires admin authentication
- Non-admin users will be redirected with error message

## Security Considerations

### MITM Detection Logic
The system treats failed/expired sessions as potential MITM attacks because:
- VRH validation failures indicate possible tampering
- Expired sessions without completion suggest abandonment (potential attack detection)
- Key mismatch errors point to interception attempts

### Data Retention
- Admin can purge all data for compliance/testing
- Audit logs track all admin actions
- Failed session data preserved for security analysis

### Best Practices
1. **Change default admin password** immediately after creation
2. **Monitor security score** regularly (aim for EXCELLENT)
3. **Review MITM trends** for suspicious patterns
4. **Investigate failed sessions** for recurring attackers
5. **Use purge feature carefully** - it's permanent

## Troubleshooting

### "Access denied: Admin privileges required"
- Your account is not an admin
- Contact system administrator or run `create_admin_user.py`

### Empty tables on dashboard
- No users/sessions in database yet
- Check database connection
- Verify PostgreSQL is running

### Security insights not loading
- Check backend logs for errors
- Verify database query permissions
- Ensure sufficient session data exists (at least 1 session)

### Purge button not working
- Must complete all 3 confirmation steps
- Type "DELETE" in exact capitals
- Check browser console for errors

## UI/UX Features

### Color Coding
- **Purple**: Users, general info
- **Blue**: Active sessions, in-progress
- **Green**: Successful, completed
- **Red**: Failed, MITM attacks
- **Yellow**: Pending, warnings
- **Orange**: Suspended

### Animations
- Framer Motion for smooth page transitions
- Loading spinners for async operations
- Hover effects on interactive elements
- Refresh button spin animation

### Responsive Design
- Glass-morphism cards with backdrop blur
- Mobile-friendly tables with horizontal scroll
- Gradient backgrounds matching brand colors
- Consistent spacing and padding (pt-24 for navbar offset)

## Future Enhancements

Potential additions for future versions:
- User ban/unban functionality
- Session force-termination
- Export data to CSV/JSON
- Email notifications for security events
- Advanced filtering (date ranges, user search)
- Real-time WebSocket updates
- User activity heatmap
- Geolocation of failed sessions
- Custom security thresholds
- Role management UI
