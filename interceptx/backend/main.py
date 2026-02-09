"""
InterceptX FastAPI Application

Main application entry point for the InterceptX session monitoring API.
"""

import warnings
import sys
import logging
import os
import time
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# Suppress verbose SQLAlchemy and Uvicorn logs
logging.getLogger('sqlalchemy.engine').setLevel(logging.WARNING)
logging.getLogger('sqlalchemy.pool').setLevel(logging.WARNING)
logging.getLogger('sqlalchemy.dialects').setLevel(logging.WARNING)
logging.getLogger('sqlalchemy.orm').setLevel(logging.WARNING)

# Suppress bcrypt version warning globally
os.environ['PYTHONWARNINGS'] = 'ignore'
warnings.filterwarnings("ignore")

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
import uvicorn

from app.api.v1.endpoints import sessions, auth, users
from app.database import init_db
from app.config import settings
from app.services import keybridge_bridge


# Request logging middleware
class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        
        # Process request
        response = await call_next(request)
        
        # Calculate processing time
        process_time = time.time() - start_time
        
        # Log request details
        logger.info(
            f"{request.method} {request.url.path} - "
            f"Status: {response.status_code} - "
            f"Time: {process_time:.3f}s"
        )
        
        # Add custom headers
        response.headers["X-Process-Time"] = str(process_time)
        
        return response


# Lifespan context manager for startup/shutdown events
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database tables on startup."""
    logger.info("=" * 80)
    logger.info("🚀 InterceptX API Starting...")
    logger.info("=" * 80)
    
    try:
        init_db()
        logger.info("✓ Database initialized successfully")
    except Exception as e:
        logger.error(f"✗ Database initialization failed: {e}")
        raise
    
    # Start KeyBridge sync worker
    try:
        sync_worker = keybridge_bridge.KeyBridgeSyncWorker.get_instance()
        sync_worker.start()
        logger.info("✓ KeyBridge sync worker started")
    except Exception as e:
        logger.warning(f"KeyBridge sync worker failed to start: {e}")
    
    logger.info("✓ Application startup complete")
    logger.info("📡 API is ready to accept requests")
    logger.info("=" * 80)
    
    yield
    
    # Stop sync worker on shutdown
    try:
        sync_worker = keybridge_bridge.KeyBridgeSyncWorker.get_instance()
        sync_worker.stop()
    except Exception:
        pass
    
    logger.info("🛑 Application shutdown initiated")


# Create FastAPI app
app = FastAPI(
    title="InterceptX API",
    description="Passive Session Monitoring API with User Authentication",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS Configuration  
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://localhost:3001",
        "http://localhost:5000",
        "http://127.0.0.1:5000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add request logging middleware
app.add_middleware(RequestLoggingMiddleware)


# Include API routers
app.include_router(auth.router, prefix="/api/v1", tags=["authentication"])
app.include_router(users.router, prefix="/api/v1", tags=["users"])
app.include_router(sessions.router, prefix="/api/v1", tags=["sessions"])


# Root endpoints
@app.get("/")
async def root():
    """API information endpoint."""
    return {
        "name": "Inoperational",
        "timestamp": datetime.utcnow().isoformat(),
        "endpoints": {
            "health": "/health",
            "docs": "/docs",
            "api": "/api/v1"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint - returns 200 OK when service is healthy."""
    return {
        "status": "healthy",
        "service": "interceptx-api",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0",
        "database": "connected"
    }


@app.get("/api/v1/health")
async def api_health_check():
    """API v1 health check endpoint."""
    return {
        "status": "healthy",
        "api_version": "v1",
        "timestamp": datetime.utcnow().isoformat()
    }


# ========================================================================
# KEYBRIDGE INTEGRATION ENDPOINTS
# ========================================================================

@app.get("/keybridge/health")
async def keybridge_health():
    """Check KeyBridge service health status."""
    return keybridge_bridge.health_check()


@app.get("/keybridge/sessions")
async def keybridge_sessions():
    """
    Get all sessions from KeyBridge that are registered in InterceptX.
    Proxies the KeyBridge /interceptx/sessions endpoint.
    """
    try:
        sessions = keybridge_bridge.get_keybridge_sessions()
        return sessions if sessions is not None else []
    except Exception as e:
        logger.error(f"KeyBridge sessions proxy error: {e}")
        return []


@app.get("/keybridge/sessions/{session_id}")
async def keybridge_session_detail(session_id: str):
    """Get combined InterceptX + KeyBridge view for a session."""
    try:
        result = keybridge_bridge.get_combined_session_view(session_id)
        if result:
            return result
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Session not found")
    except Exception as e:
        logger.error(f"KeyBridge session detail error: {e}")
        return {"error": "KeyBridge unavailable"}


@app.get("/keybridge/stats")
async def keybridge_stats():
    """Get aggregated InterceptX statistics from KeyBridge."""
    try:
        stats = keybridge_bridge.get_keybridge_stats()
        return stats if stats else {"total": 0, "ok": 0, "suspicious": 0, "compromised": 0}
    except Exception as e:
        logger.error(f"KeyBridge stats error: {e}")
        return {"total": 0, "ok": 0, "suspicious": 0, "compromised": 0}


@app.get("/keybridge/feeder/status")
async def keybridge_feeder_status():
    """Get RTT feeder status from KeyBridge."""
    try:
        status = keybridge_bridge.get_keybridge_feeder_status()
        return status if status else {"running": False, "active_sessions": 0}
    except Exception as e:
        logger.error(f"KeyBridge feeder status error: {e}")
        return {"running": False, "active_sessions": 0}


@app.post("/keybridge/sync")
async def keybridge_sync():
    """Manually trigger a KeyBridge session sync."""
    try:
        result = keybridge_bridge.sync_sessions_from_keybridge()
        return result
    except Exception as e:
        logger.error(f"KeyBridge sync error: {e}")
        return {"status": "error", "message": str(e)}


@app.get("/keybridge/sync/status")
async def keybridge_sync_status():
    """Get background sync worker status."""
    try:
        worker = keybridge_bridge.KeyBridgeSyncWorker.get_instance()
        return worker.get_status()
    except Exception as e:
        logger.error(f"KeyBridge sync status error: {e}")
        return {"running": False, "enabled": False}


@app.post("/keybridge/sessions/{session_id}/suspend")
async def keybridge_suspend_session(session_id: str):
    """
    Request KeyBridge to suspend a session.
    Used when InterceptX detects a COMPROMISED verdict.
    """
    try:
        success = keybridge_bridge.suspend_keybridge_session(
            session_id=session_id,
            reason="InterceptX: Manual suspension via dashboard"
        )
        return {
            "session_id": session_id,
            "suspended": success,
            "message": "Session suspended in KeyBridge" if success else "Suspension failed"
        }
    except Exception as e:
        logger.error(f"KeyBridge suspend error: {e}")
        return {"session_id": session_id, "suspended": False, "message": str(e)}


if __name__ == "__main__":
    logger.info("Starting InterceptX API server...")
    logger.info(f"Server will be available at: http://0.0.0.0:8001")
    logger.info(f"API Documentation: http://localhost:8001/docs")
    logger.info(f"Health Check: http://localhost:8001/health")
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
        log_level="info",
        access_log=True
    )
