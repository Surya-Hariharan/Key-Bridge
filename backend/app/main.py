from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .config.settings import settings
from .routes import auth_routes, session_routes
from .dependencies.database import init_db

app = FastAPI(
    title="KeyBridge - Secure File Exchange API",
    description="Production-grade secure file exchange with Diffie-Hellman key exchange and AES-GCM encryption",
    version="2.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure properly for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routers
app.include_router(auth_routes.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(session_routes.router, prefix="/api/v1/sessions", tags=["Sessions"])


@app.on_event("startup")
async def on_startup():
    """Initialize database on startup"""
    init_db()


@app.on_event("shutdown")
async def on_shutdown():
    """Cleanup on shutdown"""
    pass


@app.get("/")
async def root():
    """API health check"""
    return {
        "status": "online",
        "service": "KeyBridge API",
        "version": "2.0.0",
        "features": ["user-auth", "dh-key-exchange", "aes-gcm-encryption", "secure-file-transfer"]
    }


@app.get("/health")
def health():
    """Health check endpoint"""
    return {"status": "ok", "service": "keybridge", "version": "1.0.0"}


@app.get("/metrics")
def metrics():
    """Metrics endpoint (stub for monitoring)"""
    return {"status": "stub", "note": "Implement Prometheus metrics here"}
