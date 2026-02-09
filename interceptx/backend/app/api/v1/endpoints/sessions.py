"""
Session Management API Endpoints

Handles all session monitoring REST API operations.
"""

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

from app.services import interceptx_service
from app.core.models import Verdict


router = APIRouter()


# Pydantic Models for API
class SessionCreateRequest(BaseModel):
    """Request model for creating a new monitored session."""
    session_id: str
    peer_fingerprint: str
    params: Optional[dict] = None


class RTTRecordRequest(BaseModel):
    """Request model for recording RTT measurement."""
    rtt: float


class FingerprintVerifyRequest(BaseModel):  
    """Request model for fingerprint verification."""
    fingerprint: str


class SessionResponse(BaseModel):
    """Response model for session data."""
    id: str
    verdict: str
    anomaly_score: float
    last_update: datetime
    fingerprint_mismatches: int
    timing_samples: int


class SessionStatsResponse(BaseModel):
    """Response model for session statistics."""
    total: int
    ok: int
    suspicious: int
    compromised: int


# API Endpoints
@router.post("/sessions", status_code=status.HTTP_201_CREATED)
async def create_session(request: SessionCreateRequest):
    """
    Register a new session for monitoring.
    
    Args:
        request: Session creation request with session_id and peer_fingerprint
    
    Returns:
        Success message with session_id
    
    Raises:
        HTTPException: If session_id is invalid or already exists
    """
    try:
        success = interceptx_service.register_session(
            request.session_id,
            request.peer_fingerprint,
            request.params
        )
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Session already exists or invalid parameters"
            )
        return {
            "session_id": request.session_id,
            "status": "registered",
            "message": "Session registered successfully"
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/sessions", response_model=List[SessionResponse])
async def list_sessions():
    """
    Get list of all monitored sessions.
    
    Returns:
        List of session information including verdicts and scores
    """
    try:
        session_ids = interceptx_service.list_sessions()
        sessions = []
        
        for session_id in session_ids:
            status_info = interceptx_service.get_session_status(session_id)
            sessions.append(SessionResponse(
                id=session_id,
                verdict=status_info['verdict'].value,
                anomaly_score=status_info['anomaly_score'],
                last_update=datetime.now(),
                fingerprint_mismatches=status_info['fingerprint_mismatches'],
                timing_samples=status_info['timing_samples']
            ))
        
        return sessions
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/sessions/stats", response_model=SessionStatsResponse)
async def get_statistics():
    """
    Get aggregated statistics for all monitored sessions.
    
    Returns:
        Statistics showing count of OK, SUSPICIOUS, and COMPROMISED sessions
    """
    try:
        session_ids = interceptx_service.list_sessions()
        stats = {
            "total": len(session_ids),
            "ok": 0,
            "suspicious": 0,
            "compromised": 0
        }
        
        for session_id in session_ids:
            verdict = interceptx_service.check_session(session_id)
            if verdict == Verdict.OK:
                stats["ok"] += 1
            elif verdict == Verdict.SUSPICIOUS:
                stats["suspicious"] += 1
            elif verdict == Verdict.COMPROMISED:
                stats["compromised"] += 1
        
        return stats
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/sessions/{session_id}")
async def get_session(session_id: str):
    """
    Get detailed information about a specific session.
    
    Args:
        session_id: Unique session identifier
    
    Returns:
        Detailed session status including verdict, scores, and timing stats
    
    Raises:
        HTTPException: If session not found
    """
    try:
        if not interceptx_service.is_attached(session_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session {session_id} not found"
            )
        
        status_info = interceptx_service.get_session_status(session_id)
        timing_stats = interceptx_service.get_timing_statistics(session_id)
        
        return {
            "session_id": session_id,
            "verdict": status_info['verdict'].value,
            "anomaly_score": status_info['anomaly_score'],
            "fingerprint_mismatches": status_info['fingerprint_mismatches'],
            "timing_samples": status_info['timing_samples'],
            "timing_statistics": timing_stats,
            "explanation": status_info['explanation']
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/sessions/{session_id}/rtt")
async def record_rtt(session_id: str, request: RTTRecordRequest):
    """
    Record RTT measurement for a session.
    
    Args:
        session_id: Session identifier
        request: RTT measurement request
    
    Returns:
        Confirmation with current verdict
    
    Raises:
        HTTPException: If session not found or RTT invalid
    """
    try:
        if not interceptx_service.is_attached(session_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session {session_id} not found"
            )
        
        interceptx_service.record_rtt(session_id, request.rtt)
        verdict = interceptx_service.check_session(session_id)
        
        return {
            "session_id": session_id,
            "rtt": request.rtt,
            "verdict": verdict.value,
            "status": "recorded"
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/sessions/{session_id}/verify")
async def verify_fingerprint(session_id: str, request: FingerprintVerifyRequest):
    """
    Verify peer fingerprint for a session.
    
    Args:
        session_id: Session identifier
        request: Fingerprint verification request
    
    Returns:
        Verification result with current verdict
    
    Raises:
        HTTPException: If session not found
    """
    try:
        if not interceptx_service.is_attached(session_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session {session_id} not found"
            )
        
        is_match = interceptx_service.verify_fingerprint(session_id, request.fingerprint)
        verdict = interceptx_service.check_session(session_id)
        
        return {
            "session_id": session_id,
            "fingerprint_match": is_match,
            "verdict": verdict.value,
            "status": "verified"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    """
    Remove session from monitoring.
    
    Args:
        session_id: Session identifier
    
    Returns:
        Confirmation message
    
    Raises:
        HTTPException: If session not found
    """
    try:
        if not interceptx_service.is_attached(session_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session {session_id} not found"
            )
        
        success = interceptx_service.detach_session(session_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to detach session"
            )
        
        return {
            "session_id": session_id,
            "status": "detached",
            "message": "Session removed from monitoring"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
