from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .config.settings import settings
from .routes import dh_routes, oob_routes, auth_routes
from .dependencies.database import init_db

app = FastAPI(
    title="KeyBridge - Enhanced DH OOB Key Delivery API",
    description="Production-grade Diffie-Hellman key exchange with automated signed out-of-band key delivery",
    version="1.0.0"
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
app.include_router(dh_routes.router, prefix="/api/v1/dh", tags=["DH Exchange"])
app.include_router(oob_routes.router, prefix="/api/v1/oob", tags=["OOB Tokens"])
app.include_router(auth_routes.router, prefix="/api/v1/auth", tags=["Authentication"])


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
        "version": "1.0.0"
    }


@app.get("/health")
def health():
    """Health check endpoint"""
    return {"status": "ok", "service": "keybridge", "version": "1.0.0"}


@app.get("/metrics")
def metrics():
    """Metrics endpoint (stub for monitoring)"""
    return {"status": "stub", "note": "Implement Prometheus metrics here"}
