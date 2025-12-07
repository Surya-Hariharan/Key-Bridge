from fastapi import FastAPI
from .config.settings import settings
from .routes.dh_routes import router as dh_router
from .routes.oob_routes import router as oob_router
from .dependencies.database import init_db

app = FastAPI(title="Enhanced DH OOB Service")

@app.get("/health")
def health():
    return {"status": "ok"}

app.include_router(dh_router)
app.include_router(oob_router)

@app.on_event("startup")
def on_startup():
    init_db()
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .config.settings import settings
from .middleware.logging_middleware import LoggingMiddleware
from .middleware.security_middleware import SecurityMiddleware
from .routes import dh_routes, oob_routes, auth_routes

app = FastAPI(title="Enhanced DH OOB Key Delivery API")

# Middleware
app.add_middleware(LoggingMiddleware)
app.add_middleware(SecurityMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def on_startup():
    # Placeholder: initialize queues, pools, etc.
    pass

@app.on_event("shutdown")
async def on_shutdown():
    # Placeholder: close pools and cleanup
    pass

@app.get("/health")
def health():
    return {"status": "ok", "env": settings.APP_ENV}

@app.get("/metrics")
def metrics():
    return {"status": "stub"}

# Mount routers
app.include_router(dh_routes.router, prefix="/api/v1/dh")
app.include_router(oob_routes.router, prefix="/api/v1/oob")
app.include_router(auth_routes.router, prefix="/api/v1")
