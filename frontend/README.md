# Key-Bridge Frontend

A modern, secure React frontend for the Key-Bridge encrypted file transfer system.

## 🚀 Features

- **Modern UI/UX**: Built with React 18, Tailwind CSS, and Framer Motion animations
- **Dark Mode**: Full dark mode support with theme persistence
- **Responsive Design**: Mobile-first responsive layout
- **Type-Safe API**: Complete API integration with Axios interceptors
- **State Management**: Zustand for efficient global state
- **Protected Routes**: Role-based access control (RBAC) for admin features
- **Form Validation**: Real-time validation with password strength indicators
- **File Upload**: Drag-and-drop file upload with progress tracking

## 📦 Tech Stack

- **React 18.2** - UI library
- **Vite 5.0** - Build tool and dev server
- **Tailwind CSS 3.4** - Utility-first CSS framework
- **Framer Motion 10.16** - Animation library
- **React Router DOM 6.20** - Client-side routing
- **Zustand 4.4** - State management
- **Axios 1.6** - HTTP client
- **React Hot Toast** - Toast notifications
- **React Icons** - Icon library

## 🏗️ Project Structure

```
frontend/
├── src/
│   ├── components/
│   │   ├── Layout.jsx              # Main layout wrapper
│   │   ├── Navbar.jsx              # Top navigation
│   │   ├── Sidebar.jsx             # Sidebar navigation
│   │   ├── ProtectedRoute.jsx     # Route protection HOC
│   │   ├── CreateSessionModal.jsx  # Session creation modal
│   │   ├── SessionCard.jsx         # Session display card
│   │   └── FileUpload.jsx          # File upload component
│   ├── pages/
│   │   ├── LandingPage.jsx         # Public landing page
│   │   ├── LoginPage.jsx           # Login form
│   │   ├── RegisterPage.jsx        # Registration with password meter
│   │   ├── Dashboard.jsx           # User dashboard
│   │   ├── SessionsPage.jsx        # Session management
│   │   ├── AdminPanel.jsx          # Admin-only panel
│   │   └── NotFoundPage.jsx        # 404 page
│   ├── services/
│   │   └── api.js                  # API service layer
│   ├── store/
│   │   ├── authStore.js            # Authentication state
│   │   └── themeStore.js           # Theme state
│   ├── App.jsx                     # Main app component
│   ├── main.jsx                    # Entry point
│   └── index.css                   # Global styles
├── package.json
├── vite.config.js
├── tailwind.config.js
└── README.md
```

## 🎨 Key Features

### Authentication
- **Register**: Two-step registration with password strength meter
- **Login**: Secure login with JWT tokens
- **Auto-refresh**: Automatic token refresh on expiry
- **Persistent sessions**: localStorage-based session persistence

### Dashboard
- **User stats**: Total, active, completed, and suspended sessions
- **Recent sessions**: Quick access to latest sessions
- **Quick actions**: Create new sessions with one click

### Session Management
- **Create sessions**: Modal-based session creation
- **Filter & search**: Find sessions by status or search terms
- **Session details**: Expandable cards with full session info
- **Actions**: Suspend, resume, and download files

### Admin Panel
- **User management**: View all registered users
- **MITM statistics**: Security incident tracking
- **System cleanup**: Trigger cleanup for expired data

### UI Components
- **Animated transitions**: Smooth page and component animations
- **Loading states**: Spinners and skeleton loaders
- **Toast notifications**: Success/error feedback
- **Dark mode**: Complete dark theme support

## 🚀 Getting Started

### Prerequisites
- Node.js 18+ and npm
- Backend running on `http://localhost:5000`

### Installation

1. Install dependencies:
```bash
npm install
```

2. Start development server:
```bash
npm run dev
```

The app will be available at `http://localhost:3000`

### Build for Production

```bash
npm run build
```

The production build will be in the `dist/` folder.

### Preview Production Build

```bash
npm run preview
```

## 🔧 Configuration

### API Proxy
The Vite config includes a proxy to forward API requests to the backend:

```javascript
// vite.config.js
server: {
  port: 3000,
  proxy: {
    '/api': 'http://localhost:5000'
  }
}
```

### Theme Configuration
Customize colors and animations in `tailwind.config.js`:

```javascript
theme: {
  extend: {
    colors: {
      primary: { /* ... */ },
      secondary: { /* ... */ }
    },
    animation: { /* ... */ }
  }
}
```

## 📱 Pages

### Public Pages
- **/** - Landing page with features and CTA
- **/login** - Login form
- **/register** - Registration form with validation

### Protected Pages (Requires Authentication)
- **/dashboard** - User dashboard with stats
- **/sessions** - Session management interface

### Admin Pages (Requires Admin Role)
- **/admin** - Admin panel with system management

## 🔐 Authentication Flow

1. User registers or logs in
2. Backend returns JWT access & refresh tokens
3. Tokens stored in Zustand store (persisted to localStorage)
4. API service automatically injects access token in headers
5. On 401 error, automatically refreshes token
6. On refresh failure, redirects to login

## 🎨 Styling

### Custom Components
Pre-built component classes in `index.css`:
- `.btn` - Base button styles
- `.btn-primary` - Primary button
- `.btn-secondary` - Secondary button
- `.btn-danger` - Danger button
- `.input` - Form input
- `.card` - Card container
- `.badge` - Status badge

### Badge Variants
- `.badge-success` - Green (active, success)
- `.badge-warning` - Yellow (pending, warnings)
- `.badge-danger` - Red (errors, expired)
- `.badge-info` - Blue (info, suspended)

## 🔄 State Management

### Auth Store
```javascript
{
  user: null,           // Current user object
  accessToken: null,    // JWT access token
  refreshToken: null,   // JWT refresh token
  isAuthenticated: false,
  setAuth: (user, access, refresh) => {},
  logout: () => {}
}
```

### Theme Store
```javascript
{
  theme: 'light',       // 'light' or 'dark'
  toggleTheme: () => {}
}
```

## 🌐 API Integration

Complete API service with endpoints for:
- **Auth**: register, login, refresh, me
- **Sessions**: create, getAll, getById, suspend, status, downloadFile
- **Admin**: getUsers, getMitmStatistics, triggerCleanup
- **Health**: backend health check

## 🔒 Security Features

- JWT token-based authentication
- Automatic token refresh
- Protected routes with role checks
- HTTPS-ready configuration
- XSS protection via React
- CSRF token support

## 📊 Performance

- Code splitting with React.lazy
- Vite's lightning-fast HMR
- Optimized production builds
- Tree-shaking for smaller bundles
- Lazy loading of routes

## 🐛 Troubleshooting

### Port already in use
```bash
# Kill process on port 3000
npx kill-port 3000
```

### Backend connection issues
- Ensure backend is running on port 5000
- Check proxy configuration in `vite.config.js`
- Verify CORS settings in backend

### Dark mode not persisting
- Check localStorage in browser DevTools
- Verify theme store initialization

## 📝 Development Notes

- All API calls go through the centralized `api.js` service
- Protected routes automatically redirect to login if not authenticated
- Admin routes require both authentication and admin role
- Toast notifications are globally available via `react-hot-toast`

## 🚀 Deployment

### Environment Variables
Create `.env` file for production:
```env
VITE_API_URL=https://your-backend-url.com
```

### Docker
Build and serve with Nginx:
```dockerfile
FROM node:18-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
```

## 🤝 Contributing

1. Create feature branch
2. Make changes
3. Test thoroughly
4. Submit pull request

## 📄 License

MIT License - see LICENSE file for details

---

Built with ❤️ using React, Vite, and Tailwind CSS
