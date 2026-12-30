# Frontend

The [browser entry point](../../frontend/src/app/bootstrap.jsx) loads the [router](../../frontend/src/app/AppRouter.jsx). Pages and UI specific to a workflow live in [features](../../frontend/src/features). Shared components live in [shared](../../frontend/src/shared), and HTTP clients live in [api](../../frontend/src/api).

The React application uses React Router and Vite. It calls Flask at VITE_API_URL, defaulting to http://localhost:5000. Add the frontend's origin to CORS_ORIGINS when it differs from the development origins.

Sign-in credentials for a session stay in the current tab's memory. Reloading requires sign-in again. The API client serializes token refresh across concurrent requests in the tab. Server logout revokes that credential family. Client route guards control what is shown in the UI. Flask enforces permissions and transfer ownership.

The sender creates an email-invited transfer from the create form. The receiver signs in and enters the invitation code to join and download. The browser requests an opaque short-lived grant from the access route and submits it in the download header. File plaintext passes through the server. InterceptX statistics are restricted to administrators.

    npm ci
    npm run lint
    npm run build
