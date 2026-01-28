"""
Test email sending with fixed SMTP configuration
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.workers.email_worker import load_smtp_config

def test_smtp_config():
    """Test SMTP configuration loading"""
    
    print("=" * 80)
    print("SMTP CONFIGURATION TEST")
    print("=" * 80)
    print()
    
    try:
        config = load_smtp_config()
        
        print("✓ SMTP configuration loaded successfully")
        print()
        print("Configuration details:")
        print(f"  Host: {config.get('host')}")
        print(f"  Port: {config.get('port')}")
        print(f"  TLS: {config.get('use_tls')}")
        print(f"  Username: {config.get('username')}")
        print(f"  Password: {'*' * len(config.get('password', ''))}")
        print(f"  From Email: {config.get('from_email')}")
        print(f"  From Name: {config.get('from_name')}")
        print()
        
        # Verify required keys exist
        required_keys = ['host', 'port', 'use_tls', 'username', 'password', 'from_email', 'from_name']
        missing_keys = [key for key in required_keys if key not in config]
        
        if missing_keys:
            print(f"✗ FAIL: Missing required keys: {', '.join(missing_keys)}")
            return False
        
        print("✓ All required configuration keys present")
        print()
        
        # Check for old 'server' key
        if 'server' in config:
            print("⚠ WARNING: Old 'server' key found in config (should be 'host')")
        else:
            print("✓ No old 'server' key found (correct)")
        
        print()
        print("=" * 80)
        print("✓ SMTP CONFIGURATION VALID")
        print("=" * 80)
        print()
        print("IMPORTANT: Ensure SMTP_PASSWORD is a Gmail App Password")
        print("Get one at: https://myaccount.google.com/apppasswords")
        print()
        
        return True
        
    except Exception as e:
        print(f"✗ FAIL: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_smtp_config()
    sys.exit(0 if success else 1)
