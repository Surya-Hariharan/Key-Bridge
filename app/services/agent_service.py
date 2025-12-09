"""
AI Agent service for automated risk assessment and security actions using Groq
"""

import json
import asyncio
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Any, Optional, Tuple
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
import structlog
import httpx
from groq import Groq

from ..models import (
    Session, User, AgentAction, AuditLog, KeyShare, 
    SessionStatus, AgentActionType, ActionStatus
)
from ..services.email_service import EmailService
from ..config import settings

logger = structlog.get_logger(__name__)


class AgentService:
    """
    AI-powered agent for monitoring and autonomous security actions using Groq.
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.email_service = EmailService()
        
        # Initialize Groq client
        if settings.groq_api_key:
            self.groq_client = Groq(api_key=settings.groq_api_key)
        else:
            self.groq_client = None
            logger.warning("Groq API key not configured - AI features disabled")
        
        self.model = settings.groq_model
        self.timeout = settings.ai_timeout_seconds
        self.max_retries = settings.ai_max_retries
    
    async def assess_risk(self, session_id: UUID) -> Dict[str, Any]:
        """
        Assess risk for a session using Groq AI.
        
        Args:
            session_id: Session to assess
            
        Returns:
            Dict containing risk assessment results
        """
        
        try:
            # Extract features
            features = await self.extract_features(session_id)
            
            if not features:
                return {
                    "risk_score": 0.5,
                    "risk_level": "medium",
                    "anomaly_detected": False,
                    "confidence": 0.0,
                    "features": {},
                    "recommendations": ["Unable to extract features for analysis"],
                    "ai_analysis": "Feature extraction failed"
                }
            
            # Get AI analysis from Groq
            ai_analysis = await self._get_groq_analysis(features)
            
            # Parse AI response
            risk_assessment = self._parse_ai_response(ai_analysis)
            
            # Combine with feature data
            assessment = {
                "features": features,
                "ai_analysis": ai_analysis,
                **risk_assessment
            }
            
            logger.info("Risk assessment completed", 
                       session_id=str(session_id),
                       risk_level=assessment.get("risk_level"),
                       risk_score=assessment.get("risk_score"),
                       ai_provider="groq")
            
            return assessment
            
        except Exception as e:
            logger.error("Failed to assess risk", 
                        session_id=str(session_id), 
                        error=str(e))
            return {
                "risk_score": 0.5,
                "risk_level": "medium",
                "anomaly_detected": False,
                "confidence": 0.0,
                "features": features if 'features' in locals() else {},
                "recommendations": ["Risk assessment failed - manual review recommended"],
                "ai_analysis": f"Error: {str(e)}"
            }
    
    async def _get_groq_analysis(self, features: Dict[str, float]) -> str:
        """Get risk analysis from Groq AI."""
        
        if not self.groq_client:
            return "AI analysis unavailable - Groq not configured"
        
        # Prepare the prompt for Groq
        prompt = self._build_analysis_prompt(features)
        
        try:
            # Call Groq API with retry logic
            for attempt in range(self.max_retries):
                try:
                    chat_completion = self.groq_client.chat.completions.create(
                        messages=[
                            {
                                "role": "system",
                                "content": "You are a cybersecurity expert analyzing access patterns for anomalous behavior. Respond with a JSON object containing risk_score (0.0-1.0), risk_level (minimal/low/medium/high/critical), anomaly_detected (boolean), confidence (0.0-1.0), and recommendations (array of strings)."
                            },
                            {
                                "role": "user", 
                                "content": prompt
                            }
                        ],
                        model=self.model,
                        temperature=0.1,
                        max_tokens=1000
                    )
                    
                    return chat_completion.choices[0].message.content
                    
                except Exception as e:
                    if attempt == self.max_retries - 1:
                        raise
                    await asyncio.sleep(2 ** attempt)  # Exponential backoff
                    
        except Exception as e:
            logger.error("Groq API call failed", error=str(e))
            return f"AI analysis failed: {str(e)}"
    
    def _build_analysis_prompt(self, features: Dict[str, float]) -> str:
        """Build analysis prompt for Groq."""
        
        return f"""
Analyze the following session access patterns for security anomalies:

SESSION METRICS:
- Session Duration: {features.get('session_duration_minutes', 0):.1f} minutes
- Access Attempts: {features.get('access_attempts', 0)}
- Time Between Accesses: {features.get('time_between_accesses_minutes', 0):.1f} minutes
- Suspicious Email Domain: {'Yes' if features.get('suspicious_email_domain', 0) > 0 else 'No'}
- Geographic Variance: {features.get('geographic_variance', 0):.2f}
- Multiple Failed Attempts: {'Yes' if features.get('multiple_failed_attempts', 0) > 0 else 'No'}
- Unusual Timing Score: {features.get('unusual_timing_score', 0):.2f}
- Rapid Succession Flag: {'Yes' if features.get('rapid_succession_flag', 0) > 0 else 'No'}

ASSESSMENT CRITERIA:
- Normal session duration: 5-60 minutes
- Typical access attempts: 1-3 per session
- Suspicious patterns: Multiple failures, unusual timing, temporary email domains
- High risk indicators: Rapid attempts, geographic inconsistency, excessive duration

Provide your analysis as a JSON object with:
- risk_score: Float between 0.0 (safe) and 1.0 (critical)
- risk_level: One of "minimal", "low", "medium", "high", "critical"
- anomaly_detected: Boolean indicating if anomalous behavior detected
- confidence: Float between 0.0 and 1.0 indicating analysis confidence
- recommendations: Array of specific security recommendations
"""
    
    def _parse_ai_response(self, ai_response: str) -> Dict[str, Any]:
        """Parse Groq AI response into structured format."""
        
        try:
            # Try to extract JSON from response
            if "{" in ai_response and "}" in ai_response:
                start = ai_response.find("{")
                end = ai_response.rfind("}") + 1
                json_str = ai_response[start:end]
                parsed = json.loads(json_str)
                
                # Validate required fields
                risk_score = float(parsed.get("risk_score", 0.5))
                risk_level = parsed.get("risk_level", "medium")
                anomaly_detected = bool(parsed.get("anomaly_detected", False))
                confidence = float(parsed.get("confidence", 0.5))
                recommendations = parsed.get("recommendations", ["AI analysis completed"])
                
                # Ensure risk_score is in valid range
                risk_score = max(0.0, min(1.0, risk_score))
                confidence = max(0.0, min(1.0, confidence))
                
                # Validate risk_level
                valid_levels = ["minimal", "low", "medium", "high", "critical"]
                if risk_level not in valid_levels:
                    risk_level = "medium"
                
                return {
                    "risk_score": risk_score,
                    "risk_level": risk_level,
                    "anomaly_detected": anomaly_detected,
                    "confidence": confidence,
                    "recommendations": recommendations if isinstance(recommendations, list) else [str(recommendations)]
                }
                
        except (json.JSONDecodeError, KeyError, ValueError, TypeError) as e:
            logger.warning("Failed to parse AI response", error=str(e), response=ai_response[:200])
        
        # Fallback response if parsing fails
        return {
            "risk_score": 0.5,
            "risk_level": "medium",
            "anomaly_detected": False,
            "confidence": 0.3,
            "recommendations": ["AI response could not be parsed - manual review recommended"]
        }
    
    async def extract_features(self, session_id: UUID) -> Dict[str, float]:
        """
        Extract feature vector for a session for risk assessment.
        
        Args:
            session_id: Session to analyze
            
        Returns:
            Dictionary of extracted features
        """
        
        try:
            # Get session with related data
            session_stmt = select(Session).where(Session.id == session_id)
            session_result = await self.db.execute(session_stmt)
            session = session_result.scalar_one_or_none()
            
            if not session:
                return {}
            
            # Get access attempts from audit logs
            audit_stmt = select(AuditLog).where(
                AuditLog.resource_id == str(session_id),
                AuditLog.action.in_(["session_access_attempt", "session_access_granted"])
            ).order_by(AuditLog.timestamp)
            
            audit_result = await self.db.execute(audit_stmt)
            access_logs = audit_result.scalars().all()
            
            # Calculate session duration
            if session.last_accessed_at and session.created_at:
                session_duration = (session.last_accessed_at - session.created_at).total_seconds() / 60
            else:
                session_duration = 0
            
            # Count access attempts
            access_attempts = len([log for log in access_logs if "attempt" in log.action])
            failed_attempts = len([log for log in access_logs 
                                  if log.action == "session_access_attempt" and 
                                  not any(l.timestamp > log.timestamp and 
                                         l.action == "session_access_granted" and
                                         (l.timestamp - log.timestamp).total_seconds() < 60 
                                         for l in access_logs)])
            
            # Calculate time between accesses
            access_times = [log.timestamp for log in access_logs if "granted" in log.action]
            time_between_accesses = 0
            if len(access_times) > 1:
                time_diffs = [(access_times[i+1] - access_times[i]).total_seconds() / 60 
                             for i in range(len(access_times)-1)]
                time_between_accesses = sum(time_diffs) / len(time_diffs) if time_diffs else 0
            
            # Check email domain suspiciousness
            email_domain = session.recipient_email.split('@')[1].lower() if '@' in session.recipient_email else ""
            suspicious_domains = {'tempmail.com', '10minutemail.com', 'guerrillamail.com', 
                                'throwaway.email', 'temp-mail.org'}
            suspicious_email_domain = 1.0 if email_domain in suspicious_domains else 0.0
            
            # Geographic variance (mock calculation - would use IP geolocation in practice)
            geographic_variance = 0.1  # Placeholder for geographic analysis
            
            # Multiple failed attempts flag
            multiple_failed_attempts = 1.0 if failed_attempts >= 3 else 0.0
            
            # Unusual timing score (access outside business hours)
            unusual_timing_score = 0.0
            if access_times:
                for access_time in access_times:
                    hour = access_time.hour
                    # Consider 22:00-06:00 and weekends as unusual
                    if hour >= 22 or hour <= 6:
                        unusual_timing_score += 0.3
                    if access_time.weekday() >= 5:  # Weekend
                        unusual_timing_score += 0.2
                unusual_timing_score = min(unusual_timing_score, 1.0)
            
            # Rapid succession flag (multiple accesses within short time)
            rapid_succession_flag = 0.0
            if len(access_times) > 1:
                for i in range(len(access_times)-1):
                    if (access_times[i+1] - access_times[i]).total_seconds() < 60:
                        rapid_succession_flag = 1.0
                        break
            
            features = {
                'session_duration_minutes': session_duration,
                'access_attempts': access_attempts,
                'time_between_accesses_minutes': time_between_accesses,
                'suspicious_email_domain': suspicious_email_domain,
                'geographic_variance': geographic_variance,
                'multiple_failed_attempts': multiple_failed_attempts,
                'unusual_timing_score': unusual_timing_score,
                'rapid_succession_flag': rapid_succession_flag
            }
            
            return features
            
        except Exception as e:
            logger.error("Failed to extract features", 
                        session_id=str(session_id), 
                        error=str(e))
            return {}
    
    async def assess_risk(self, session_id: UUID) -> Dict[str, Any]:
        """
        Assess risk for a session using Groq AI.
        
        Args:
            session_id: Session to assess
            
        Returns:
            Dict containing risk assessment results
        """
        
        try:
            # Extract features
            features = await self.extract_features(session_id)
            
            if not features:
                return {
                    "risk_score": 0.5,
                    "risk_level": "medium",
                    "anomaly_detected": False,
                    "confidence": 0.0,
                    "features": {},
                    "recommendations": ["Unable to extract features for analysis"]
                }
            
            # Prepare AI prompt
            ai_prompt = self._build_risk_assessment_prompt(features)
            
            # Call Groq API for risk assessment
            try:
                response = await asyncio.wait_for(
                    asyncio.create_task(self._call_groq_api(ai_prompt)),
                    timeout=self.ai_timeout
                )
                
                # Parse AI response
                ai_assessment = self._parse_ai_response(response)
                
            except asyncio.TimeoutError:
                logger.warning("Groq API timeout", session_id=str(session_id))
                ai_assessment = {
                    "risk_score": 0.5,
                    "risk_level": "medium", 
                    "anomaly_detected": False,
                    "confidence": 0.3,
                    "recommendations": ["AI analysis timed out - manual review recommended"]
                }
            except Exception as e:
                logger.error("Groq API error", session_id=str(session_id), error=str(e))
                ai_assessment = {
                    "risk_score": 0.5,
                    "risk_level": "medium",
                    "anomaly_detected": False,
                    "confidence": 0.2,
                    "recommendations": ["AI analysis failed - manual review recommended"]
                }
            
            # Combine with feature data
            assessment = {
                **ai_assessment,
                "features": features,
                "session_id": str(session_id)
            }
            
            logger.info("Risk assessment completed", 
                       session_id=str(session_id),
                       risk_level=assessment['risk_level'],
                       risk_score=assessment['risk_score'],
                       anomaly_detected=assessment['anomaly_detected'])
            
            return assessment
            
        except Exception as e:
            logger.error("Failed to assess risk", 
                        session_id=str(session_id), 
                        error=str(e))
            return {
                "risk_score": 0.5,
                "risk_level": "medium",
                "anomaly_detected": False,
                "confidence": 0.0,
                "features": {},
                "recommendations": ["Risk assessment failed - manual review recommended"]
            }
    
    # Groq AI now handles recommendation generation
    # Old _generate_recommendations method removed
    
    async def trigger_action(self, 
                           session_id: UUID, 
                           action_type: AgentActionType,
                           risk_score: float,
                           rationale: str) -> UUID:
        """
        Trigger an autonomous agent action.
        
        Args:
            session_id: Target session
            action_type: Type of action to take
            risk_score: Risk score that triggered action
            rationale: Reason for taking action
            
        Returns:
            AgentAction UUID
        """
        
        try:
            # Create agent action record
            action = AgentAction(
                id=uuid4(),
                session_id=session_id,
                action_type=action_type,
                risk_score=risk_score,
                rationale=rationale,
                status=ActionStatus.PENDING,
                triggered_at=datetime.now(timezone.utc)
            )
            
            self.db.add(action)
            await self.db.commit()
            
            # Execute action based on type
            success = False
            error_message = None
            
            try:
                if action_type == AgentActionType.SUSPEND_SESSION:
                    success = await self._execute_suspend_session(session_id, rationale)
                elif action_type == AgentActionType.REKEY_SESSION:
                    success = await self._execute_rekey_session(session_id)
                elif action_type == AgentActionType.NOTIFY_OWNER:
                    success = await self._execute_notify_owner(session_id, risk_score, rationale)
                elif action_type == AgentActionType.BLOCK_ACCESS:
                    success = await self._execute_block_access(session_id, rationale)
                else:
                    error_message = f"Unknown action type: {action_type}"
                    
            except Exception as e:
                error_message = str(e)
                logger.error("Failed to execute agent action", 
                           action_id=str(action.id), 
                           error=str(e))
            
            # Update action status
            if success:
                action.status = ActionStatus.COMPLETED
                action.completed_at = datetime.now(timezone.utc)
            else:
                action.status = ActionStatus.FAILED
                action.error_message = error_message
            
            await self.db.commit()
            
            logger.info("Agent action triggered", 
                       action_id=str(action.id),
                       session_id=str(session_id),
                       action_type=action_type.value,
                       success=success)
            
            return action.id
            
        except Exception as e:
            await self.db.rollback()
            logger.error("Failed to trigger agent action", 
                        session_id=str(session_id), 
                        error=str(e))
            raise
    
    async def _execute_suspend_session(self, session_id: UUID, reason: str) -> bool:
        """Execute session suspension."""
        
        from ..services.session_service import SessionService
        session_service = SessionService(self.db)
        return await session_service.suspend_session(session_id, f"Agent: {reason}")
    
    async def _execute_rekey_session(self, session_id: UUID) -> bool:
        """Execute session rekeying."""
        
        try:
            from ..services.session_service import SessionService
            session_service = SessionService(self.db)
            await session_service.rekey_session(session_id)
            return True
        except Exception as e:
            logger.error("Failed to rekey session", session_id=str(session_id), error=str(e))
            return False
    
    async def _execute_notify_owner(self, session_id: UUID, risk_score: float, rationale: str) -> bool:
        """Execute owner notification."""
        
        try:
            # Get session and owner
            stmt = select(Session).join(User).where(Session.id == session_id)
            result = await self.db.execute(stmt)
            session = result.scalar_one_or_none()
            
            if not session:
                return False
            
            # Get owner details
            owner_stmt = select(User).where(User.id == session.owner_id)
            owner_result = await self.db.execute(owner_stmt)
            owner = owner_result.scalar_one_or_none()
            
            if not owner:
                return False
            
            message = (f"High risk activity detected on your session {session_id}. "
                      f"Risk score: {risk_score:.2f}. Reason: {rationale}")
            
            await self.email_service.send_security_notification(
                recipient_email=owner.email,
                user_name=f"{owner.first_name} {owner.last_name}",
                message=message,
                notification_type="security_alert"
            )
            
            return True
            
        except Exception as e:
            logger.error("Failed to notify owner", session_id=str(session_id), error=str(e))
            return False
    
    async def _execute_block_access(self, session_id: UUID, reason: str) -> bool:
        """Execute access blocking by suspending session."""
        
        return await self._execute_suspend_session(session_id, f"Access blocked: {reason}")
    
    async def monitor_sessions(self) -> List[Dict[str, Any]]:
        """
        Monitor all active sessions for risk assessment.
        
        Returns:
            List of assessment results for sessions requiring attention
        """
        
        try:
            # Get active sessions
            stmt = select(Session).where(Session.status == SessionStatus.ACTIVE)
            result = await self.db.execute(stmt)
            sessions = result.scalars().all()
            
            assessments = []
            
            for session in sessions:
                try:
                    assessment = await self.assess_risk(session.id)
                    
                    # Only include sessions with elevated risk
                    if assessment['risk_score'] >= 0.4:
                        assessment['session_id'] = str(session.id)
                        assessment['recipient_email'] = session.recipient_email
                        assessments.append(assessment)
                        
                        # Auto-trigger actions for high risk
                        if assessment['risk_score'] >= 0.8:
                            await self.trigger_action(
                                session.id,
                                AgentActionType.SUSPEND_SESSION,
                                assessment['risk_score'],
                                f"Critical risk detected: {', '.join(assessment['recommendations'][:2])}"
                            )
                        elif assessment['risk_score'] >= 0.6:
                            await self.trigger_action(
                                session.id,
                                AgentActionType.NOTIFY_OWNER,
                                assessment['risk_score'],
                                f"High risk detected: {assessment['recommendations'][0] if assessment['recommendations'] else 'Anomalous behavior'}"
                            )
                            
                except Exception as e:
                    logger.error("Failed to assess session", 
                               session_id=str(session.id), 
                               error=str(e))
                    continue
            
            logger.info("Session monitoring completed", 
                       total_sessions=len(sessions),
                       elevated_risk_sessions=len(assessments))
            
            return assessments
            
        except Exception as e:
            logger.error("Failed to monitor sessions", error=str(e))
            return []
    
    async def get_agent_actions(self, 
                               session_id: Optional[UUID] = None,
                               limit: int = 50) -> List[Dict[str, Any]]:
        """
        Get agent actions history.
        
        Args:
            session_id: Optional session filter
            limit: Maximum number of actions to return
            
        Returns:
            List of agent action dictionaries
        """
        
        stmt = select(AgentAction)
        
        if session_id:
            stmt = stmt.where(AgentAction.session_id == session_id)
        
        stmt = stmt.order_by(AgentAction.triggered_at.desc()).limit(limit)
        
        result = await self.db.execute(stmt)
        actions = result.scalars().all()
        
        return [
            {
                "action_id": str(action.id),
                "session_id": str(action.session_id),
                "action_type": action.action_type.value,
                "risk_score": action.risk_score,
                "rationale": action.rationale,
                "status": action.status.value,
                "triggered_at": action.triggered_at.isoformat(),
                "completed_at": action.completed_at.isoformat() if action.completed_at else None,
                "error_message": action.error_message
            }
            for action in actions
        ]