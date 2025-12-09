"""
AI Agent service for automated risk assessment and security actions
"""

import json
import pickle
import numpy as np
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Any, Optional, Tuple
from uuid import UUID, uuid4
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import joblib
import structlog

from ..models import (
    Session, User, AgentAction, AuditLog, KeyShare, 
    SessionStatus, AgentActionType, ActionStatus
)
from ..services.email_service import EmailService

logger = structlog.get_logger(__name__)


class AgentService:
    """
    AI-powered agent for monitoring and autonomous security actions.
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.email_service = EmailService()
        self.model_path = Path("data/models")
        self.model_path.mkdir(parents=True, exist_ok=True)
        self.anomaly_model = None
        self.scaler = None
        self._load_or_create_model()
    
    def _load_or_create_model(self):
        """Load existing model or create new one."""
        
        model_file = self.model_path / "anomaly_model.joblib"
        scaler_file = self.model_path / "scaler.joblib"
        
        try:
            if model_file.exists() and scaler_file.exists():
                self.anomaly_model = joblib.load(model_file)
                self.scaler = joblib.load(scaler_file)
                logger.info("Loaded existing anomaly detection model")
            else:
                self._create_initial_model()
                logger.info("Created new anomaly detection model")
        except Exception as e:
            logger.warning("Failed to load model, creating new one", error=str(e))
            self._create_initial_model()
    
    def _create_initial_model(self):
        """Create initial anomaly detection model."""
        
        # Create simple Isolation Forest model
        self.anomaly_model = IsolationForest(
            contamination=0.1,  # 10% expected anomalies
            random_state=42,
            n_estimators=100
        )
        
        # Create scaler
        self.scaler = StandardScaler()
        
        # Train on synthetic baseline data
        baseline_data = self._generate_baseline_features()
        scaled_data = self.scaler.fit_transform(baseline_data)
        self.anomaly_model.fit(scaled_data)
        
        # Save model
        self._save_model()
    
    def _generate_baseline_features(self) -> np.ndarray:
        """Generate baseline feature data for initial model training."""
        
        # Generate synthetic "normal" behavior patterns
        np.random.seed(42)
        n_samples = 1000
        
        # Normal patterns:
        # - Session duration: 5-60 minutes
        # - Access attempts: 1-3 per session
        # - Time between accesses: 0-30 minutes
        # - Email domains: common domains
        # - Geographic consistency: low variation
        
        features = []
        for _ in range(n_samples):
            features.append([
                np.random.normal(25, 10),     # session_duration_minutes
                np.random.poisson(1.5),       # access_attempts
                np.random.exponential(10),    # time_between_accesses_minutes
                np.random.choice([0, 1], p=[0.8, 0.2]),  # suspicious_email_domain
                np.random.normal(0.1, 0.05),  # geographic_variance
                np.random.choice([0, 1], p=[0.95, 0.05]),  # multiple_failed_attempts
                np.random.normal(0.05, 0.02), # unusual_timing_score
                np.random.choice([0, 1], p=[0.98, 0.02]),  # rapid_succession_flag
            ])
        
        return np.array(features)
    
    def _save_model(self):
        """Save trained model and scaler."""
        
        try:
            joblib.dump(self.anomaly_model, self.model_path / "anomaly_model.joblib")
            joblib.dump(self.scaler, self.model_path / "scaler.joblib")
            logger.info("Model saved successfully")
        except Exception as e:
            logger.error("Failed to save model", error=str(e))
    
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
                time_between_accesses = np.mean(time_diffs) if time_diffs else 0
            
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
            
            logger.info("Features extracted", 
                       session_id=str(session_id), 
                       features=features)
            
            return features
            
        except Exception as e:
            logger.error("Failed to extract features", 
                        session_id=str(session_id), 
                        error=str(e))
            return {}
    
    async def assess_risk(self, session_id: UUID) -> Dict[str, Any]:
        """
        Assess risk for a session using ML model.
        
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
            
            # Prepare feature vector
            feature_vector = np.array([[
                features['session_duration_minutes'],
                features['access_attempts'],
                features['time_between_accesses_minutes'],
                features['suspicious_email_domain'],
                features['geographic_variance'],
                features['multiple_failed_attempts'],
                features['unusual_timing_score'],
                features['rapid_succession_flag']
            ]])
            
            # Scale features
            scaled_features = self.scaler.transform(feature_vector)
            
            # Predict anomaly
            anomaly_score = self.anomaly_model.decision_function(scaled_features)[0]
            is_anomaly = self.anomaly_model.predict(scaled_features)[0] == -1
            
            # Convert anomaly score to risk score (0-1)
            # Isolation Forest returns negative values for anomalies
            risk_score = max(0.0, min(1.0, 0.5 - (anomaly_score / 2)))
            
            # Determine risk level
            if risk_score >= 0.8:
                risk_level = "critical"
            elif risk_score >= 0.6:
                risk_level = "high"
            elif risk_score >= 0.4:
                risk_level = "medium"
            elif risk_score >= 0.2:
                risk_level = "low"
            else:
                risk_level = "minimal"
            
            # Generate recommendations
            recommendations = self._generate_recommendations(features, risk_score)
            
            # Calculate confidence based on feature consistency
            confidence = min(1.0, sum(v for v in features.values() if isinstance(v, (int, float))) / 10)
            
            assessment = {
                "risk_score": risk_score,
                "risk_level": risk_level,
                "anomaly_detected": is_anomaly,
                "confidence": confidence,
                "features": features,
                "recommendations": recommendations,
                "anomaly_score": anomaly_score
            }
            
            logger.info("Risk assessment completed", 
                       session_id=str(session_id),
                       risk_level=risk_level,
                       risk_score=risk_score,
                       anomaly_detected=is_anomaly)
            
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
    
    def _generate_recommendations(self, features: Dict[str, float], risk_score: float) -> List[str]:
        """Generate recommendations based on features and risk score."""
        
        recommendations = []
        
        if risk_score >= 0.8:
            recommendations.append("CRITICAL: Suspend session immediately")
            recommendations.append("Investigate all access attempts")
            recommendations.append("Contact session owner for verification")
        
        if features.get('suspicious_email_domain', 0) > 0:
            recommendations.append("Review recipient email domain for legitimacy")
        
        if features.get('multiple_failed_attempts', 0) > 0:
            recommendations.append("Monitor for brute force attempts")
            recommendations.append("Consider implementing rate limiting")
        
        if features.get('unusual_timing_score', 0) > 0.3:
            recommendations.append("Verify access outside normal business hours")
        
        if features.get('rapid_succession_flag', 0) > 0:
            recommendations.append("Review rapid consecutive access attempts")
        
        if features.get('access_attempts', 0) > 5:
            recommendations.append("High number of access attempts - verify legitimacy")
        
        if features.get('session_duration_minutes', 0) > 120:
            recommendations.append("Extended session duration - monitor activity")
        
        if risk_score >= 0.6:
            recommendations.append("Enable enhanced monitoring")
            recommendations.append("Require additional verification")
        elif risk_score <= 0.2:
            recommendations.append("Session appears normal - continue monitoring")
        
        if not recommendations:
            recommendations.append("No specific recommendations - continue normal monitoring")
        
        return recommendations
    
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