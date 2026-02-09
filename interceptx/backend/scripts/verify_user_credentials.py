"""
User Credentials Verification Script

Verifies that users in the database have correct password hashes
and tests password verification functionality.

Usage:
    python scripts/verify_user_credentials.py
"""

import sys
from pathlib import Path

# Ensure we can import from app
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.database import SessionLocal
from app.models.database import User
from app.auth import verify_password, get_password_hash


def main():
    """Verify all users in database and their credentials."""
    print("\n" + "="*70)
    print("🔍 USER DATABASE VERIFICATION")
    print("="*70)
    
    db = SessionLocal()
    
    # Get all users
    users = db.query(User).all()
    
    print(f"\n📊 Total users in database: {len(users)}")
    
    if len(users) == 0:
        print("\n⚠️  NO USERS FOUND! Creating default users...")
        
        # Create surya user
        surya = User(
            username="surya",
            email="surya@interceptx.com",
            full_name="Surya",
            hashed_password=get_password_hash("surya"),
            role="user",
            is_active=True,
            is_superuser=False
        )
        db.add(surya)
        
        # Create admin user
        admin = User(
            username="admin",
            email="admin@interceptx.local",
            full_name="Administrator",
            hashed_password=get_password_hash("secure123"),
            role="admin",
            is_active=True,
            is_superuser=True
        )
        db.add(admin)
        
        db.commit()
        print("  ✓ Created user: surya (password: surya)")
        print("  ✓ Created user: admin (password: secure123)")
        
        # Refresh list
        users = db.query(User).all()
    
    print("\n👥 User Details:")
    print("-" * 70)
    for user in users:
        print(f"\n  Username: {user.username}")
        print(f"  Email:    {user.email}")
        print(f"  Role:     {user.role}")
        print(f"  Active:   {user.is_active}")
        print(f"  Hash:     {user.hashed_password[:30]}... (length: {len(user.hashed_password)})")
        
        # Test password verification
        if user.username == "surya":
            test_pass = "surya"
            try:
                result = verify_password(test_pass, user.hashed_password)
                print(f"  ✓ Password 'surya' verification: {'✅ PASS' if result else '❌ FAIL'}")
            except Exception as e:
                print(f"  ❌ Password verification error: {e}")
        
        if user.username == "admin":
            test_pass = "secure123"
            try:
                result = verify_password(test_pass, user.hashed_password)
                print(f"  ✓ Password 'secure123' verification: {'✅ PASS' if result else '❌ FAIL'}")
            except Exception as e:
                print(f"  ❌ Password verification error: {e}")
    
    db.close()
    
    print("\n" + "="*70)
    print("✅ VERIFICATION COMPLETE")
    print("="*70)
    print("\n💡 Login credentials:")
    print("   Username: surya      Password: surya")
    print("   Username: admin      Password: secure123")
    print("\n" + "="*70 + "\n")


if __name__ == "__main__":
    main()
