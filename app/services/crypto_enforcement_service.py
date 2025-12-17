"""
Cryptographic enforcement service
Orchestrates DH key agreement, symmetric key derivation, and VRH validation
"""

import sys
import os
import uuid
import json
from datetime import datetime, timezone
from typing import Optional, Dict, Any, Tuple
import structlog

# Add src to path for importing crypto modules
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'src'))

from dh.dh_keygen import generate_keypair
from dh.dh_exchange import perform_exchange
from dh.dh_kdf import kdf
from aead.aes_gcm import encrypt_file_aes_gcm, decrypt_file_aes_gcm

from ..database import db_manager
from ..utils.vrh import VariableRoundHash

logger = structlog.get_logger(__name__)


class CryptoEnforcementService:
    """
    Cryptographic enforcement for secure session key agreement.
    
    Security Rules:
    - Private keys never stored in database
    - All key agreement done server-side
    - VRH validates integrity of DH exchange
    - Session blocked if VRH validation fails
    """
    
    @staticmethod
    def initialize_session_crypto(
        session_id: str,
        sender_id: str,
        receiver_id: str
    ) -> Dict[str, Any]:
        """
        Initialize cryptographic setup for a session (sender side).
        
        Generates sender's DH key pair and creates VRH record.
        Private key returned but NEVER stored.
        
        Args:
            session_id: UUID of session
            sender_id: UUID of sender
            receiver_id: UUID of receiver
            
        Returns:
            dict: {
                'public_key': bytes,
                'private_key': bytes,  # Keep in memory only!
                'vrh_hash': str,
                'rounds': int
            }
        """
        try:
            # Generate sender's DH key pair
            private_key, public_key = generate_keypair()
            
            logger.info(
                "Generated DH key pair",
                session_id=session_id,
                public_key_length=len(public_key)
            )
            
            # Store public key in database (NEVER private key)
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO dh_keys (session_id, public_a, created_at)
                    VALUES (%s, %s, %s)
                    RETURNING id
                    """,
                    (session_id, public_key, datetime.now(timezone.utc))
                )
                
                result = cursor.fetchone()
                
                if not result:
                    raise Exception("Failed to store DH public key")
                
                logger.info("Stored sender's public key", session_id=session_id)
            
            # Create VRH record (will be completed when receiver joins)
            # Initial VRH only includes sender's public key and metadata
            metadata = {
                'session_id': session_id,
                'sender_id': sender_id,
                'receiver_id': receiver_id,
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'phase': 'initialized'
            }
            
            # Placeholder VRH until receiver provides public key
            vrh_hash, rounds, input_metadata = VariableRoundHash.hash_session_data(
                public_a=public_key,
                public_b=b'\x00' * 32,  # Placeholder until receiver joins
                metadata=metadata
            )
            
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO vrh_records (
                        session_id, hash_value, rounds, input_metadata, created_at
                    ) VALUES (%s, %s, %s, %s, %s)
                    """,
                    (session_id, vrh_hash, rounds, json.dumps(input_metadata), datetime.now(timezone.utc))
                )
            
            logger.info("Created initial VRH record", session_id=session_id, rounds=rounds)
            
            return {
                'public_key': public_key,
                'private_key': private_key,  # Caller must keep secure in memory
                'vrh_hash': vrh_hash,
                'rounds': rounds
            }
            
        except Exception as e:
            logger.error("Failed to initialize session crypto", error=str(e), session_id=session_id)
            raise
    
    @staticmethod
    def complete_session_crypto(
        session_id: str,
        receiver_id: str,
        sender_public_key: bytes
    ) -> Dict[str, Any]:
        """
        Complete cryptographic setup when receiver joins (receiver side).
        
        Generates receiver's DH key pair and updates VRH.
        
        Args:
            session_id: UUID of session
            receiver_id: UUID of receiver
            sender_public_key: Sender's public key from database
            
        Returns:
            dict: {
                'public_key': bytes,
                'private_key': bytes,  # Keep in memory only!
                'vrh_hash': str,
                'rounds': int,
                'sender_public': bytes
            }
        """
        try:
            # Generate receiver's DH key pair
            private_key, public_key = generate_keypair()
            
            logger.info(
                "Generated receiver DH key pair",
                session_id=session_id,
                public_key_length=len(public_key)
            )
            
            # Update dh_keys with receiver's public key
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE dh_keys
                    SET public_b = %s, updated_at = %s
                    WHERE session_id = %s
                    RETURNING public_a
                    """,
                    (public_key, datetime.now(timezone.utc), session_id)
                )
                
                result = cursor.fetchone()
                
                if not result:
                    raise Exception("Failed to update DH keys with receiver public key")
                
                stored_public_a = bytes(result['public_a'])
                logger.info("Updated receiver's public key", session_id=session_id)
            
            # Verify sender's public key matches database
            if stored_public_a != sender_public_key:
                logger.error("Sender public key mismatch - potential tampering", session_id=session_id)
                raise Exception("Public key mismatch detected")
            
            # Update VRH with complete key exchange
            with db_manager.get_cursor() as cursor:
                # Get session metadata
                cursor.execute(
                    """
                    SELECT sender_id, receiver_id, created_at
                    FROM sessions
                    WHERE session_id = %s
                    """,
                    (session_id,)
                )
                
                session = cursor.fetchone()
                
                if not session:
                    raise Exception("Session not found")
                
                metadata = {
                    'session_id': session_id,
                    'sender_id': session['sender_id'],
                    'receiver_id': session['receiver_id'],
                    'timestamp': session['created_at'].isoformat(),
                    'phase': 'completed'
                }
                
                # Compute final VRH with both public keys
                vrh_hash, rounds, input_metadata = VariableRoundHash.hash_session_data(
                    public_a=sender_public_key,
                    public_b=public_key,
                    metadata=metadata
                )
                
                # Update VRH record
                cursor.execute(
                    """
                    UPDATE vrh_records
                    SET hash_value = %s,
                        rounds = %s,
                        input_metadata = %s,
                        validated_at = %s
                    WHERE session_id = %s
                    """,
                    (vrh_hash, rounds, json.dumps(input_metadata), datetime.now(timezone.utc), session_id)
                )
            
            logger.info("Updated VRH with complete key exchange", session_id=session_id, rounds=rounds)
            
            return {
                'public_key': public_key,
                'private_key': private_key,
                'vrh_hash': vrh_hash,
                'rounds': rounds,
                'sender_public': sender_public_key
            }
            
        except Exception as e:
            logger.error("Failed to complete session crypto", error=str(e), session_id=session_id)
            raise
    
    @staticmethod
    def derive_session_key(
        private_key: bytes,
        peer_public_key: bytes,
        session_id: str,
        validate_vrh: bool = True
    ) -> Optional[bytes]:
        """
        Derive symmetric session key from DH exchange.
        
        Validates VRH before deriving key to ensure no tampering.
        
        Args:
            private_key: Own private key (from memory, never DB)
            peer_public_key: Peer's public key
            session_id: UUID of session
            validate_vrh: If True, validates VRH before key derivation
            
        Returns:
            bytes: 32-byte symmetric key, or None if VRH validation fails
        """
        try:
            # Validate VRH if requested
            if validate_vrh:
                is_valid = CryptoEnforcementService.validate_session_vrh(session_id)
                
                if not is_valid:
                    logger.error("VRH validation failed - blocking key derivation", session_id=session_id)
                    
                    # Block session
                    with db_manager.get_cursor() as cursor:
                        cursor.execute(
                            "SELECT block_session_on_vrh_failure(%s)",
                            (session_id,)
                        )
                    
                    return None
            
            # Perform DH exchange to get shared secret
            shared_secret = perform_exchange(private_key, peer_public_key)
            
            logger.info(
                "Computed DH shared secret",
                session_id=session_id,
                secret_length=len(shared_secret)
            )
            
            # Derive session key using KDF
            session_key = kdf(
                shared_secret=shared_secret,
                info=f"session:{session_id}".encode('utf-8'),
                length=32
            )
            
            logger.info("Derived session key", session_id=session_id, key_length=len(session_key))
            
            return session_key
            
        except Exception as e:
            logger.error("Failed to derive session key", error=str(e), session_id=session_id)
            return None
    
    @staticmethod
    def validate_session_vrh(session_id: str) -> bool:
        """
        Validate VRH for a session to detect tampering.
        
        Args:
            session_id: UUID of session
            
        Returns:
            bool: True if valid, False if tampered or missing data
        """
        try:
            with db_manager.get_cursor() as cursor:
                # Get DH keys
                cursor.execute(
                    """
                    SELECT public_a, public_b
                    FROM dh_keys
                    WHERE session_id = %s
                    """,
                    (session_id,)
                )
                
                dh_keys = cursor.fetchone()
                
                if not dh_keys or not dh_keys['public_b']:
                    logger.warning("Incomplete DH keys - cannot validate VRH", session_id=session_id)
                    return False
                
                public_a = bytes(dh_keys['public_a'])
                public_b = bytes(dh_keys['public_b'])
                
                # Get VRH record
                cursor.execute(
                    """
                    SELECT hash_value, rounds, input_metadata
                    FROM vrh_records
                    WHERE session_id = %s
                    """,
                    (session_id,)
                )
                
                vrh_record = cursor.fetchone()
                
                if not vrh_record:
                    logger.warning("VRH record not found", session_id=session_id)
                    return False
                
                # Get session metadata
                cursor.execute(
                    """
                    SELECT sender_id, receiver_id, created_at
                    FROM sessions
                    WHERE session_id = %s
                    """,
                    (session_id,)
                )
                
                session = cursor.fetchone()
                
                if not session:
                    logger.warning("Session not found", session_id=session_id)
                    return False
                
                # Reconstruct metadata
                metadata = {
                    'session_id': session_id,
                    'sender_id': session['sender_id'],
                    'receiver_id': session['receiver_id'],
                    'timestamp': session['created_at'].isoformat(),
                    'phase': 'completed'
                }
                
                # Verify VRH
                is_valid = VariableRoundHash.verify_session_data(
                    public_a=public_a,
                    public_b=public_b,
                    metadata=metadata,
                    expected_hash=vrh_record['hash_value'],
                    rounds=vrh_record['rounds']
                )
                
                # Update validation attempt
                cursor.execute(
                    """
                    UPDATE vrh_records
                    SET validation_attempts = validation_attempts + 1,
                        last_validation_at = %s
                    WHERE session_id = %s
                    """,
                    (datetime.now(timezone.utc), session_id)
                )
                
                if is_valid:
                    logger.info("VRH validation successful", session_id=session_id)
                else:
                    logger.error("VRH validation FAILED - tampering detected", session_id=session_id)
                
                return is_valid
                
        except Exception as e:
            logger.error("VRH validation error", error=str(e), session_id=session_id)
            return False
    
    @staticmethod
    def get_session_public_keys(session_id: str) -> Optional[Dict[str, bytes]]:
        """
        Get public keys for a session from database.
        
        Args:
            session_id: UUID of session
            
        Returns:
            dict: {'public_a': bytes, 'public_b': bytes} or None
        """
        try:
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    """
                    SELECT public_a, public_b
                    FROM dh_keys
                    WHERE session_id = %s
                    """,
                    (session_id,)
                )
                
                result = cursor.fetchone()
                
                if not result:
                    return None
                
                return {
                    'public_a': bytes(result['public_a']) if result['public_a'] else None,
                    'public_b': bytes(result['public_b']) if result['public_b'] else None
                }
                
        except Exception as e:
            logger.error("Failed to get public keys", error=str(e), session_id=session_id)
            return None
    
    @staticmethod
    def encrypt_file_for_session(
        session_id: str,
        private_key: bytes,
        peer_public_key: bytes,
        file_data: bytes
    ) -> Optional[Dict[str, Any]]:
        """
        Encrypt file data using session-derived key.
        
        Args:
            session_id: UUID of session
            private_key: Own private key
            peer_public_key: Peer's public key
            file_data: File content to encrypt
            
        Returns:
            dict: {'ciphertext': bytes, 'nonce': bytes, 'tag': bytes} or None
        """
        try:
            # Derive session key
            session_key = CryptoEnforcementService.derive_session_key(
                private_key=private_key,
                peer_public_key=peer_public_key,
                session_id=session_id,
                validate_vrh=True
            )
            
            if not session_key:
                logger.error("Cannot encrypt - key derivation failed", session_id=session_id)
                return None
            
            # Encrypt using AES-GCM
            ciphertext, nonce, tag = encrypt_file_aes_gcm(file_data, session_key)
            
            logger.info(
                "File encrypted",
                session_id=session_id,
                plaintext_size=len(file_data),
                ciphertext_size=len(ciphertext)
            )
            
            return {
                'ciphertext': ciphertext,
                'nonce': nonce,
                'tag': tag
            }
            
        except Exception as e:
            logger.error("File encryption failed", error=str(e), session_id=session_id)
            return None
    
    @staticmethod
    def decrypt_file_for_session(
        session_id: str,
        private_key: bytes,
        peer_public_key: bytes,
        ciphertext: bytes,
        nonce: bytes,
        tag: bytes
    ) -> Optional[bytes]:
        """
        Decrypt file data using session-derived key.
        
        Args:
            session_id: UUID of session
            private_key: Own private key
            peer_public_key: Peer's public key
            ciphertext: Encrypted file content
            nonce: Encryption nonce
            tag: Authentication tag
            
        Returns:
            bytes: Decrypted file data or None
        """
        try:
            # Derive session key
            session_key = CryptoEnforcementService.derive_session_key(
                private_key=private_key,
                peer_public_key=peer_public_key,
                session_id=session_id,
                validate_vrh=True
            )
            
            if not session_key:
                logger.error("Cannot decrypt - key derivation failed", session_id=session_id)
                return None
            
            # Decrypt using AES-GCM
            plaintext = decrypt_file_aes_gcm(ciphertext, nonce, tag, session_key)
            
            logger.info(
                "File decrypted",
                session_id=session_id,
                ciphertext_size=len(ciphertext),
                plaintext_size=len(plaintext)
            )
            
            return plaintext
            
        except Exception as e:
            logger.error("File decryption failed", error=str(e), session_id=session_id)
            return None
