#!/usr/bin/env python3
"""
Generate a secure master key for split-key encryption.
The master key is used to encrypt server-side key halves.
"""

import secrets
import os
from pathlib import Path


def generate_master_key(length: int = 32) -> str:
    """
    Generate a cryptographically secure random master key.
    
    Args:
        length: Key length in bytes (default: 32 for AES-256)
    
    Returns:
        Hex-encoded master key
    """
    key_bytes = secrets.token_bytes(length)
    return key_bytes.hex()


def save_to_env_file(key: str, env_file: str = "config/dev.env"):
    """
    Add or update MASTER_KEY in the environment file.
    
    Args:
        key: Hex-encoded master key
        env_file: Path to environment file
    """
    env_path = Path(env_file)
    
    if not env_path.exists():
        print(f"Error: {env_file} not found")
        return False
    
    # Read existing content
    lines = env_path.read_text().splitlines()
    
    # Check if MASTER_KEY already exists
    key_exists = False
    updated_lines = []
    
    for line in lines:
        if line.startswith("MASTER_KEY="):
            updated_lines.append(f"MASTER_KEY={key}")
            key_exists = True
        else:
            updated_lines.append(line)
    
    # Add if not exists
    if not key_exists:
        updated_lines.append(f"MASTER_KEY={key}")
    
    # Write back
    env_path.write_text("\n".join(updated_lines) + "\n")
    
    return True


def main():
    print("=" * 60)
    print("Key-Bridge Master Key Generator")
    print("=" * 60)
    print()
    
    # Generate key
    print("Generating 256-bit master key...")
    master_key = generate_master_key(32)
    
    print(f"✓ Master key generated: {master_key}")
    print()
    
    # Ask user if they want to save to env file
    response = input("Save to config/dev.env? (y/n): ").lower().strip()
    
    if response == 'y':
        if save_to_env_file(master_key):
            print("✓ Master key saved to config/dev.env")
            print()
            print("IMPORTANT SECURITY NOTES:")
            print("  1. This key encrypts server-side key halves")
            print("  2. Loss of this key means encrypted files cannot be decrypted")
            print("  3. Never commit this key to version control")
            print("  4. In production, use environment variables or HSM")
            print("  5. Rotate this key periodically")
            print()
        else:
            print("✗ Failed to save master key")
    else:
        print()
        print("Master key NOT saved to file.")
        print("Copy this key to your environment configuration:")
        print()
        print(f"MASTER_KEY={master_key}")
        print()
    
    # Also generate JWT secret if needed
    print()
    response = input("Generate new JWT secret? (y/n): ").lower().strip()
    
    if response == 'y':
        jwt_secret = secrets.token_urlsafe(64)
        print(f"✓ JWT secret generated: {jwt_secret}")
        print()
        
        # Update env file
        env_path = Path("config/dev.env")
        if env_path.exists():
            lines = env_path.read_text().splitlines()
            updated_lines = []
            
            for line in lines:
                if line.startswith("JWT_SECRET="):
                    updated_lines.append(f"JWT_SECRET={jwt_secret}")
                else:
                    updated_lines.append(line)
            
            env_path.write_text("\n".join(updated_lines) + "\n")
            print("✓ JWT secret saved to config/dev.env")
    
    print()
    print("=" * 60)
    print("Setup complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
