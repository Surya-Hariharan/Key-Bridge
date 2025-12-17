"""
Variable Round Hash (VRH) implementation
Tamper-resistant hashing with variable rounds for detecting modifications
"""

import hashlib
import json
from typing import Dict, Any, Tuple


class VariableRoundHash:
    """
    Variable Round Hash implementation for tamper detection.
    
    Uses SHA-256 with variable rounds to make rainbow table attacks
    and precomputation harder. The number of rounds varies based on
    input entropy to balance security and performance.
    """
    
    MIN_ROUNDS = 100
    MAX_ROUNDS = 10000
    DEFAULT_ROUNDS = 1000
    
    @staticmethod
    def calculate_rounds(data: bytes) -> int:
        """
        Calculate number of hash rounds based on input entropy.
        
        Args:
            data: Input data to hash
            
        Returns:
            int: Number of rounds to use (between MIN and MAX)
        """
        # Use first hash to derive round count
        initial_hash = hashlib.sha256(data).digest()
        
        # Convert first 4 bytes to integer
        entropy_value = int.from_bytes(initial_hash[:4], byteorder='big')
        
        # Map to rounds range
        rounds = VariableRoundHash.MIN_ROUNDS + (
            entropy_value % (VariableRoundHash.MAX_ROUNDS - VariableRoundHash.MIN_ROUNDS)
        )
        
        return rounds
    
    @staticmethod
    def hash_data(
        data: bytes,
        rounds: int = None,
        deterministic: bool = False
    ) -> Tuple[str, int]:
        """
        Compute Variable Round Hash.
        
        Args:
            data: Data to hash
            rounds: Number of rounds (None = auto-calculate)
            deterministic: If True, use DEFAULT_ROUNDS instead of calculating
            
        Returns:
            tuple: (hex_hash, rounds_used)
        """
        if rounds is None:
            if deterministic:
                rounds = VariableRoundHash.DEFAULT_ROUNDS
            else:
                rounds = VariableRoundHash.calculate_rounds(data)
        
        # Ensure rounds within bounds
        rounds = max(
            VariableRoundHash.MIN_ROUNDS,
            min(rounds, VariableRoundHash.MAX_ROUNDS)
        )
        
        # Initial hash
        current_hash = data
        
        # Iterative hashing
        for i in range(rounds):
            # Include round number in hash to prevent attacks
            round_data = current_hash + i.to_bytes(4, byteorder='big')
            current_hash = hashlib.sha256(round_data).digest()
        
        # Final hash as hex string
        final_hash = current_hash.hex()
        
        return final_hash, rounds
    
    @staticmethod
    def verify_hash(
        data: bytes,
        expected_hash: str,
        rounds: int
    ) -> bool:
        """
        Verify data against expected VRH hash.
        
        Args:
            data: Data to verify
            expected_hash: Expected hex hash
            rounds: Number of rounds used in original hash
            
        Returns:
            bool: True if hash matches, False otherwise
        """
        try:
            computed_hash, _ = VariableRoundHash.hash_data(
                data,
                rounds=rounds,
                deterministic=False
            )
            return computed_hash == expected_hash
        except Exception:
            return False
    
    @staticmethod
    def hash_session_data(
        public_a: bytes,
        public_b: bytes,
        metadata: Dict[str, Any]
    ) -> Tuple[str, int, Dict[str, Any]]:
        """
        Hash session cryptographic data for tamper detection.
        
        Combines:
        - DH public key A
        - DH public key B
        - Session metadata (sender_id, receiver_id, session_id, timestamps)
        
        Args:
            public_a: Sender's public key bytes
            public_b: Receiver's public key bytes
            metadata: Session metadata dictionary
            
        Returns:
            tuple: (hex_hash, rounds, input_metadata)
        """
        # Construct deterministic input
        components = {
            'public_a_hex': public_a.hex(),
            'public_b_hex': public_b.hex(),
            'metadata': metadata
        }
        
        # Serialize to canonical JSON (sorted keys)
        json_data = json.dumps(components, sort_keys=True, separators=(',', ':'))
        data_bytes = json_data.encode('utf-8')
        
        # Compute VRH
        hash_value, rounds = VariableRoundHash.hash_data(data_bytes)
        
        # Store what was hashed for verification
        input_metadata = {
            'public_a_length': len(public_a),
            'public_b_length': len(public_b),
            'metadata_keys': sorted(metadata.keys()),
            'timestamp': metadata.get('timestamp'),
            'session_id': metadata.get('session_id')
        }
        
        return hash_value, rounds, input_metadata
    
    @staticmethod
    def verify_session_data(
        public_a: bytes,
        public_b: bytes,
        metadata: Dict[str, Any],
        expected_hash: str,
        rounds: int
    ) -> bool:
        """
        Verify session data hasn't been tampered with.
        
        Args:
            public_a: Sender's public key bytes
            public_b: Receiver's public key bytes
            metadata: Session metadata dictionary
            expected_hash: Expected VRH hash
            rounds: Number of rounds used in original hash
            
        Returns:
            bool: True if data matches hash, False if tampered
        """
        # Reconstruct input exactly as in hash_session_data
        components = {
            'public_a_hex': public_a.hex(),
            'public_b_hex': public_b.hex(),
            'metadata': metadata
        }
        
        json_data = json.dumps(components, sort_keys=True, separators=(',', ':'))
        data_bytes = json_data.encode('utf-8')
        
        # Verify
        return VariableRoundHash.verify_hash(data_bytes, expected_hash, rounds)
    
    @staticmethod
    def detect_tampering(
        stored_hash: str,
        stored_rounds: int,
        current_public_a: bytes,
        current_public_b: bytes,
        current_metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Detect if session data has been tampered with.
        
        Returns detailed tampering report.
        
        Args:
            stored_hash: Original VRH hash from database
            stored_rounds: Original round count
            current_public_a: Current public key A
            current_public_b: Current public key B
            current_metadata: Current metadata
            
        Returns:
            dict: {
                'valid': bool,
                'tampered': bool,
                'expected_hash': str,
                'computed_hash': str,
                'rounds': int
            }
        """
        # Compute hash of current data
        computed_hash, _ = VariableRoundHash.hash_session_data(
            current_public_a,
            current_public_b,
            current_metadata
        )
        
        # Compare with stored hash (using original rounds)
        valid = VariableRoundHash.verify_session_data(
            current_public_a,
            current_public_b,
            current_metadata,
            stored_hash,
            stored_rounds
        )
        
        return {
            'valid': valid,
            'tampered': not valid,
            'expected_hash': stored_hash,
            'computed_hash': computed_hash,
            'rounds': stored_rounds
        }
