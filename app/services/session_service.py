"""
Session service for managing DH key exchange sessions
"""

import json
from datetime import datetime, timezone, timedelta
from typing import Dict, Tuple, Optional, Any
from uuid import uuid4, UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload
import structlog

from ..models import Session, User, EncryptedFile, KeyShare, SessionStatus
from ..services.crypto_service import CryptoService
from ..services.email_service import EmailService

logger = structlog.get_logger(__name__)


class SessionService:
    """
    Service for managing DH key exchange sessions with split key delivery.
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.crypto_service = CryptoService()
        self.email_service = EmailService()
    
    async def create_session(self, 
                           user_id: UUID, 
                           recipient_email: str,
                           document_path: Optional[str] = None,
                           document_name: Optional[str] = None,
                           expires_hours: int = 24) -> Dict[str, Any]:
        """
        Create a new DH session with key generation and splitting.
        
        Args:
            user_id: Owner's user ID
            recipient_email: Email for OOB delivery
            document_path: Path to document to encrypt (optional)
            document_name: Human-readable document name
            expires_hours: Session expiry in hours
            
        Returns:
            Dict containing session details and in-band key half
        """
        
        try:
            # Generate DH keypair
            private_key, public_key = self.crypto_service.generate_dh_keypair()
            
            # For demo purposes, generate a "peer" public key
            # In real usage, this would come from the recipient
            peer_private, peer_public = self.crypto_service.generate_dh_keypair()
            
            # Compute shared secret
            shared_secret = self.crypto_service.compute_dh_shared_secret(private_key, peer_public)
            
            # Derive AES key and display string
            aes_key = self.crypto_service.derive_aes_key(shared_secret)
            display_string = self.crypto_service.derive_display_string(shared_secret)
            
            # Split display string
            half_inband, half_oob = self.crypto_service.split_display_string(display_string)
            
            # Generate half hashes for verification
            half_inband_hash = self.crypto_service.generate_half_hash(half_inband)
            half_oob_hash = self.crypto_service.generate_half_hash(half_oob)
            
            # Encrypt AES key for storage
            encrypted_aes_key = self.crypto_service.encrypt_aes_key(aes_key)
            
            # Calculate expiry
            expires_at = datetime.now(timezone.utc) + timedelta(hours=expires_hours)
            
            # Create session record
            session = Session(
                id=uuid4(),
                owner_id=user_id,
                recipient_email=recipient_email,
                status=SessionStatus.ACTIVE,
                dh_params={
                    "our_public": self.crypto_service._encode_public_key(public_key),
                    "peer_public": self.crypto_service._encode_public_key(peer_public),
                    "display_string": display_string  # For verification purposes only
                },
                aes_key_encrypted=encrypted_aes_key,
                half_inband_hash=half_inband_hash,
                half_oob_hash=half_oob_hash,
                document_name=document_name,
                expires_at=expires_at
            )
            
            self.db.add(session)
            
            # Create key share records
            inband_share = KeyShare(
                id=uuid4(),
                session_id=session.id,
                share_type="inband",
                delivery_method="direct",
                delivered_at=datetime.now(timezone.utc)
            )
            
            oob_share = KeyShare(
                id=uuid4(),
                session_id=session.id,
                share_type="oob",
                delivery_method="email",
                recipient_email=recipient_email
            )
            
            self.db.add(inband_share)
            self.db.add(oob_share)
            
            # Handle document encryption if provided
            encrypted_file_id = None
            if document_path:
                encrypted_file_id = await self._encrypt_document(
                    session.id, aes_key, document_path, document_name
                )
            
            await self.db.commit()
            
            # Send OOB email asynchronously (would be done via Celery in production)
            try:
                await self.email_service.send_oob_email(
                    recipient_email=recipient_email,
                    session_id=str(session.id),
                    half_oob=half_oob,
                    document_name=document_name,
                    expires_at=expires_at
                )
                
                # Mark OOB share as delivered
                oob_share.delivered_at = datetime.now(timezone.utc)
                await self.db.commit()
                
            except Exception as e:
                logger.error("Failed to send OOB email", 
                           session_id=str(session.id), 
                           error=str(e))
                # Don't fail the session creation, but mark delivery failure
                oob_share.delivery_error = str(e)
                await self.db.commit()
            
            logger.info("Session created successfully", 
                       session_id=str(session.id),
                       recipient_email=recipient_email,
                       has_document=document_path is not None)
            
            return {
                "session_id": str(session.id),
                "half_inband": half_inband,
                "recipient_email": recipient_email,
                "document_name": document_name,
                "expires_at": expires_at.isoformat(),
                "encrypted_file_id": encrypted_file_id,
                "oob_delivered": oob_share.delivered_at is not None
            }
            
        except Exception as e:
            await self.db.rollback()
            logger.error("Failed to create session", 
                        user_id=str(user_id), 
                        error=str(e))
            raise
    
    async def verify_access(self, 
                           session_id: UUID, 
                           half_inband: str, 
                           half_oob: str) -> Dict[str, Any]:
        """
        Verify access to session using both key halves.
        
        Args:
            session_id: Session UUID
            half_inband: In-band half from sender
            half_oob: OOB half from email
            
        Returns:
            Dict containing access result and session info
        """
        
        try:
            # Get session
            stmt = select(Session).where(
                Session.id == session_id,
                Session.status == SessionStatus.ACTIVE
            )
            result = await self.db.execute(stmt)
            session = result.scalar_one_or_none()
            
            if not session:
                return {
                    "access_granted": False,
                    "error": "Session not found or inactive"
                }
            
            # Check expiry
            if session.expires_at and session.expires_at < datetime.now(timezone.utc):
                return {
                    "access_granted": False,
                    "error": "Session has expired"
                }
            
            # Verify key halves
            inband_valid = self.crypto_service.verify_half_hash(
                half_inband, session.half_inband_hash
            )
            oob_valid = self.crypto_service.verify_half_hash(
                half_oob, session.half_oob_hash
            )
            
            if not (inband_valid and oob_valid):
                # Log failed attempt
                logger.warning("Invalid key halves provided", 
                             session_id=str(session_id),
                             inband_valid=inband_valid,
                             oob_valid=oob_valid)
                return {
                    "access_granted": False,
                    "error": "Invalid key halves"
                }
            
            # Reconstruct display string and verify
            reconstructed = self.crypto_service.join_display_halves(half_inband, half_oob)
            expected = session.dh_params.get("display_string")
            
            if reconstructed != expected:
                logger.error("Display string reconstruction failed", 
                           session_id=str(session_id))
                return {
                    "access_granted": False,
                    "error": "Key reconstruction failed"
                }
            
            # Update last accessed
            session.last_accessed_at = datetime.now(timezone.utc)
            await self.db.commit()
            
            logger.info("Session access granted", 
                       session_id=str(session_id))
            
            return {
                "access_granted": True,
                "session_id": str(session_id),
                "document_name": session.document_name,
                "owner_email": session.recipient_email,  # This might be confusing, consider owner lookup
                "expires_at": session.expires_at.isoformat() if session.expires_at else None
            }
            
        except Exception as e:
            logger.error("Failed to verify access", 
                        session_id=str(session_id), 
                        error=str(e))
            raise
    
    async def download_file(self, 
                           session_id: UUID, 
                           half_inband: str, 
                           half_oob: str) -> Optional[bytes]:
        """
        Download and decrypt file using verified key halves.
        
        Args:
            session_id: Session UUID
            half_inband: In-band half
            half_oob: OOB half
            
        Returns:
            Decrypted file bytes or None if not accessible
        """
        
        try:
            # First verify access
            access_result = await self.verify_access(session_id, half_inband, half_oob)
            
            if not access_result.get("access_granted"):
                logger.warning("File download denied", 
                             session_id=str(session_id),
                             reason=access_result.get("error"))
                return None
            
            # Get session and file
            stmt = select(Session).options(
                selectinload(Session.encrypted_files)
            ).where(Session.id == session_id)
            result = await self.db.execute(stmt)
            session = result.scalar_one()
            
            if not session.encrypted_files:
                logger.warning("No encrypted files found", session_id=str(session_id))
                return None
            
            # Get the first (and typically only) file
            encrypted_file = session.encrypted_files[0]
            
            # Decrypt AES key
            aes_key = self.crypto_service.decrypt_aes_key(session.aes_key_encrypted)
            
            # Read and decrypt file data
            with open(encrypted_file.file_path, 'rb') as f:
                encrypted_data = f.read()
            
            decrypted_data = self.crypto_service.decrypt_file_data(aes_key, encrypted_data)
            
            # Log download
            logger.info("File downloaded successfully", 
                       session_id=str(session_id),
                       file_size=len(decrypted_data))
            
            return decrypted_data
            
        except Exception as e:
            logger.error("Failed to download file", 
                        session_id=str(session_id), 
                        error=str(e))
            raise
    
    async def rekey_session(self, session_id: UUID) -> Dict[str, Any]:
        """
        Generate new keys for an existing session (for agent-triggered rekeying).
        
        Args:
            session_id: Session to rekey
            
        Returns:
            Dict containing new key information
        """
        
        try:
            # Get session
            stmt = select(Session).where(Session.id == session_id)
            result = await self.db.execute(stmt)
            session = result.scalar_one_or_none()
            
            if not session:
                raise ValueError(f"Session {session_id} not found")
            
            # Generate new DH keypair
            private_key, public_key = self.crypto_service.generate_dh_keypair()
            
            # Keep peer public key from existing session
            peer_public_encoded = session.dh_params["peer_public"]
            peer_public = self.crypto_service._decode_public_key(peer_public_encoded)
            
            # Compute new shared secret
            shared_secret = self.crypto_service.compute_dh_shared_secret(private_key, peer_public)
            
            # Derive new keys
            new_aes_key = self.crypto_service.derive_aes_key(shared_secret)
            new_display_string = self.crypto_service.derive_display_string(shared_secret)
            
            # Split new display string
            new_half_inband, new_half_oob = self.crypto_service.split_display_string(new_display_string)
            
            # Generate new hashes
            new_half_inband_hash = self.crypto_service.generate_half_hash(new_half_inband)
            new_half_oob_hash = self.crypto_service.generate_half_hash(new_half_oob)
            
            # Encrypt new AES key
            new_encrypted_aes_key = self.crypto_service.encrypt_aes_key(new_aes_key)
            
            # Update session
            session.dh_params = {
                "our_public": self.crypto_service._encode_public_key(public_key),
                "peer_public": peer_public_encoded,
                "display_string": new_display_string
            }
            session.aes_key_encrypted = new_encrypted_aes_key
            session.half_inband_hash = new_half_inband_hash
            session.half_oob_hash = new_half_oob_hash
            session.rekeyed_at = datetime.now(timezone.utc)
            
            await self.db.commit()
            
            # Send new OOB key
            await self.email_service.send_oob_email(
                recipient_email=session.recipient_email,
                session_id=str(session_id),
                half_oob=new_half_oob,
                document_name=session.document_name,
                expires_at=session.expires_at
            )
            
            logger.info("Session rekeyed successfully", session_id=str(session_id))
            
            return {
                "session_id": str(session_id),
                "new_half_inband": new_half_inband,
                "rekeyed_at": session.rekeyed_at.isoformat()
            }
            
        except Exception as e:
            await self.db.rollback()
            logger.error("Failed to rekey session", 
                        session_id=str(session_id), 
                        error=str(e))
            raise
    
    async def suspend_session(self, session_id: UUID, reason: str) -> bool:
        """
        Suspend a session (agent-triggered security action).
        
        Args:
            session_id: Session to suspend
            reason: Reason for suspension
            
        Returns:
            True if successful
        """
        
        try:
            stmt = update(Session).where(Session.id == session_id).values(
                status=SessionStatus.SUSPENDED,
                suspended_at=datetime.now(timezone.utc),
                suspension_reason=reason
            )
            await self.db.execute(stmt)
            await self.db.commit()
            
            logger.info("Session suspended", 
                       session_id=str(session_id), 
                       reason=reason)
            
            return True
            
        except Exception as e:
            await self.db.rollback()
            logger.error("Failed to suspend session", 
                        session_id=str(session_id), 
                        error=str(e))
            return False
    
    async def get_user_sessions(self, user_id: UUID) -> list[Dict[str, Any]]:
        """
        Get all sessions for a user.
        
        Args:
            user_id: User ID
            
        Returns:
            List of session dictionaries
        """
        
        stmt = select(Session).where(Session.owner_id == user_id).order_by(Session.created_at.desc())
        result = await self.db.execute(stmt)
        sessions = result.scalars().all()
        
        return [
            {
                "session_id": str(s.id),
                "recipient_email": s.recipient_email,
                "document_name": s.document_name,
                "status": s.status.value,
                "created_at": s.created_at.isoformat(),
                "expires_at": s.expires_at.isoformat() if s.expires_at else None,
                "last_accessed_at": s.last_accessed_at.isoformat() if s.last_accessed_at else None,
                "rekeyed_at": s.rekeyed_at.isoformat() if s.rekeyed_at else None,
                "suspended_at": s.suspended_at.isoformat() if s.suspended_at else None,
                "suspension_reason": s.suspension_reason
            }
            for s in sessions
        ]
    
    async def _encrypt_document(self, 
                               session_id: UUID, 
                               aes_key: bytes, 
                               document_path: str, 
                               document_name: Optional[str]) -> UUID:
        """
        Encrypt and store document.
        
        Args:
            session_id: Associated session
            aes_key: AES key for encryption
            document_path: Path to source document
            document_name: Human-readable name
            
        Returns:
            EncryptedFile UUID
        """
        
        # Read document
        with open(document_path, 'rb') as f:
            document_data = f.read()
        
        # Encrypt
        encrypted_data = self.crypto_service.encrypt_file_data(aes_key, document_data)
        
        # Generate storage path
        file_id = uuid4()
        storage_path = f"data/encrypted_messages/{file_id}.enc"
        
        # Ensure directory exists
        import os
        os.makedirs(os.path.dirname(storage_path), exist_ok=True)
        
        # Write encrypted file
        with open(storage_path, 'wb') as f:
            f.write(encrypted_data)
        
        # Create database record
        encrypted_file = EncryptedFile(
            id=file_id,
            session_id=session_id,
            original_name=document_name or os.path.basename(document_path),
            file_path=storage_path,
            file_size=len(document_data),
            content_type="application/octet-stream"
        )
        
        self.db.add(encrypted_file)
        
        return file_id