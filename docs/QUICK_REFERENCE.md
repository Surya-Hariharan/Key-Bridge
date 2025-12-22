# Key-Bridge Quick Reference Guide

## File Naming Conventions

### Backend (Python)
- **Modules/Files**: `snake_case.py` (e.g., `auth_service.py`)
- **Classes**: `PascalCase` (e.g., `class AdminService`)
- **Functions**: `snake_case()` (e.g., `def get_users_with_stats()`)
- **Constants**: `UPPER_SNAKE_CASE` (e.g., `MAX_UPLOAD_SIZE_MB`)
- **Private**: `_leading_underscore()` for internal use

### Frontend (React/JavaScript)
- **Components**: `PascalCase.jsx` (e.g., `AdminDashboard.jsx`)
- **Pages**: `PascalCase.jsx` (e.g., `LoginPage.jsx`)
- **Utilities**: `camelCase.js` (e.g., `utils.js`)
- **Services**: `camelCase.js` (e.g., `api.js`)
- **Stores**: `camelCase.js` (e.g., `authStore.js`)
- **Hooks**: `useCamelCase` (e.g., `useAuth`)

## Directory Structure Rules

### Backend
```
app/
├── main.py              # Main application & routes
├── database.py          # Database connection
├── config/              # Configuration files
├── services/            # Business logic
├── utils/               # Shared utilities
├── workers/             # Background tasks
└── tests/
    ├── integration/     # Integration tests
    └── unit/           # Unit tests
```

### Frontend
```
src/
├── components/          # Reusable UI components
├── pages/              # Page-level components
├── services/           # API clients
├── store/              # State management
└── lib/                # Utilities & helpers
```

## API Endpoint Patterns

### Resource Naming
- Use **plural nouns** for collections: `/users`, `/sessions`
- Use **kebab-case** for multi-word endpoints: `/change-password`
- Use **resource IDs** in path: `/sessions/<session_id>`

### HTTP Methods
- `GET` - Retrieve resource(s)
- `POST` - Create new resource
- `PATCH` - Partial update
- `PUT` - Full replacement
- `DELETE` - Remove resource

### Examples
```
GET    /sessions           # List all sessions
POST   /sessions/create    # Create new session
GET    /sessions/:id       # Get specific session
PATCH  /sessions/:id       # Update session
DELETE /sessions/:id       # Delete session
```

## Import Conventions

### Backend (Python)
```python
# Standard library imports
import os
from datetime import datetime

# Third-party imports
from flask import Flask, jsonify
from pydantic import BaseSettings

# Local application imports
from app.services.auth_service import AuthService
from app.utils.decorators import require_auth
```

### Frontend (JavaScript)
```javascript
// React & third-party
import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import axios from 'axios'

// Local components
import Logo from '../components/Logo'
import Navbar from '../components/Navbar'

// Services & utilities
import { authAPI } from '../services/api'
import { useAuthStore } from '../store/authStore'
```

## Testing Structure

### Test File Naming
- Integration tests: `test_<feature>_integration.py` or `test_<feature>.py`
- Unit tests: `test_<module>_unit.py`
- Test classes: `class Test<FeatureName>`
- Test methods: `def test_<scenario>()`

### Example
```python
# app/tests/integration/test_user_deletion.py
class TestUserDeletion:
    def test_delete_normal_user_succeeds(self):
        pass
    
    def test_delete_admin_user_fails(self):
        pass
```

## Code Organization Best Practices

### 1. Single Responsibility
Each file/module should have ONE clear purpose.

### 2. Layered Architecture
- **Routes/Pages**: Handle HTTP/UI
- **Services**: Business logic
- **Utils**: Shared functionality
- **Database**: Data access

### 3. Dependency Direction
```
Routes → Services → Database
Pages → Store → API
```

### 4. Avoid Circular Imports
If A imports B, B should NOT import A.

## Common Patterns

### Backend Service Pattern
```python
class SomeService:
    @staticmethod
    def get_resource(resource_id: str) -> Tuple[Optional[Dict], Optional[str]]:
        try:
            # Business logic here
            return result, None
        except Exception as e:
            return None, str(e)
```

### Frontend API Client Pattern
```javascript
export const someAPI = {
  getResource: (id) => api.get(`/resource/${id}`),
  createResource: (data) => api.post('/resource', data),
  updateResource: (id, data) => api.patch(`/resource/${id}`, data),
  deleteResource: (id) => api.delete(`/resource/${id}`)
}
```

### Frontend Component Pattern
```jsx
const MyComponent = () => {
  const [state, setState] = useState(initialState)
  
  useEffect(() => {
    // Side effects
  }, [dependencies])
  
  const handleAction = async () => {
    // Event handlers
  }
  
  return (
    // JSX
  )
}

export default MyComponent
```

## Quick Commands

### Backend
```bash
# Run Flask app
python app/main.py

# Run tests
pytest app/tests/

# Check code style
flake8 app/

# Format code
black app/
```

### Frontend
```bash
# Start dev server
npm run dev

# Build for production
npm run build

# Run linter
npm run lint
```

## File Location Checklist

Before creating a new file, ask:

1. **Is it a component?** → `frontend/src/components/`
2. **Is it a page?** → `frontend/src/pages/`
3. **Is it an API endpoint?** → Add to `app/main.py` or create service
4. **Is it business logic?** → `app/services/`
5. **Is it a utility function?** → `app/utils/` or `frontend/src/lib/`
6. **Is it a test?** → `app/tests/integration/` or `app/tests/unit/`
7. **Is it a background task?** → `app/workers/`

---

*Quick Reference Guide - Last Updated: December 22, 2025*
