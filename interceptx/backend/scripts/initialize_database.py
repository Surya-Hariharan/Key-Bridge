"""
Database Initialization Script

Creates database tables and initial admin user.
Run this script to set up the database for the first time.

Usage:
    python scripts/initialize_database.py
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from app.database import init_db, SessionLocal
from app.models.database import User
from app.auth import get_password_hash


def create_initial_users():
    """Create initial admin and operator users."""
    db = SessionLocal()
    
    try:
        # Check if admin exists
        admin_exists = db.query(User).filter(User.username == "admin").first()
        
        if not admin_exists:
            # Create admin user
            admin = User(
                username="admin",
                email="admin@interceptx.local",
                full_name="System Administrator",
                hashed_password=get_password_hash("secure123"),
                role="admin",
                is_active=True,
                is_superuser=True
            )
            db.add(admin)
            print("✅ Created admin user (username: admin, password: secure123)")
        
        # Check if operator exists
        operator_exists = db.query(User).filter(User.username == "operator").first()
        
        if not operator_exists:
            # Create operator user
            operator = User(
                username="operator",
                email="operator@interceptx.local",
                full_name="System Operator",
                hashed_password=get_password_hash("monitor456"),
                role="operator",
                is_active=True,
                is_superuser=False
            )
            db.add(operator)
            print("✅ Created operator user (username: operator, password: monitor456)")
        
        db.commit()
        
        if not admin_exists or not operator_exists:
            print("\n🎉 Database initialized successfully!")
            print("\nDefault credentials:")
            print("  Admin    - username: admin    password: secure123")
            print("  Operator - username: operator password: monitor456")
            print("\n⚠️  Please change these passwords after first login!\n")
        else:
            print("✅ Database already initialized with default users")
    
    except Exception as e:
        print(f"❌ Error creating users: {e}")
        db.rollback()
    finally:
        db.close()


def main():
    """Initialize database and create initial data."""
    print("🔧 Initializing InterceptX database...")
    
    try:
        # Create all tables
        init_db()
        print("✅ Database tables created")
        
        # Create initial users
        create_initial_users()
        
    except Exception as e:
        print(f"❌ Error initializing database: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
