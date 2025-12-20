"""
Create Admin User Script
Run this script to create an admin user for testing the admin dashboard.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import psycopg2
from argon2 import PasswordHasher
from datetime import datetime, timezone

# Database connection
DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'keybridge',
    'user': 'postgres',
    'password': 'postgres'
}

def create_admin_user(email, password):
    """Create an admin user"""
    try:
        # Connect to database
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        # Check if user already exists
        cursor.execute("SELECT id, role FROM users WHERE email = %s", (email,))
        existing = cursor.fetchone()
        
        if existing:
            user_id, current_role = existing
            if current_role == 'ADMIN':
                print(f"✓ User {email} is already an admin")
                return
            else:
                # Update existing user to admin
                cursor.execute(
                    "UPDATE users SET role = 'ADMIN', updated_at = %s WHERE email = %s",
                    (datetime.now(timezone.utc), email)
                )
                conn.commit()
                print(f"✓ Updated user {email} to ADMIN role")
                return
        
        # Hash password
        ph = PasswordHasher()
        password_hash = ph.hash(password)
        
        # Create admin user
        cursor.execute(
            """
            INSERT INTO users (email, password_hash, role, is_active, created_at, updated_at)
            VALUES (%s, %s, 'ADMIN', true, %s, %s)
            RETURNING id
            """,
            (email, password_hash, datetime.now(timezone.utc), datetime.now(timezone.utc))
        )
        
        user_id = cursor.fetchone()[0]
        conn.commit()
        
        print(f"✓ Created admin user: {email}")
        print(f"  User ID: {user_id}")
        print(f"  Role: ADMIN")
        print(f"\nYou can now login with:")
        print(f"  Email: {email}")
        print(f"  Password: {password}")
        
    except Exception as e:
        print(f"✗ Error: {e}")
    finally:
        if conn:
            cursor.close()
            conn.close()


if __name__ == '__main__':
    print("=" * 50)
    print("Create Admin User for Key-Bridge")
    print("=" * 50)
    
    # Default admin credentials
    admin_email = input("Enter admin email (default: admin@keybridge.com): ").strip()
    if not admin_email:
        admin_email = "admin@keybridge.com"
    
    admin_password = input("Enter admin password (default: Admin@123): ").strip()
    if not admin_password:
        admin_password = "Admin@123"
    
    create_admin_user(admin_email, admin_password)
    
    print("\n" + "=" * 50)
    print("Done! You can now login and access /admin")
    print("=" * 50)
