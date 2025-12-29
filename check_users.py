"""Check actual users in database"""
import sys
sys.path.insert(0, '.')
from app.database import db_manager

db_manager.init_pool('postgresql://postgres:Surya2006pgs@localhost:5432/keybridge')

with db_manager.get_cursor() as cursor:
    cursor.execute("SELECT id, email, is_active FROM users ORDER BY created_at DESC LIMIT 5")
    users = cursor.fetchall()
    
    print("Active users:")
    for u in users:
        print(f"  - {u['email']} (ID: {u['id']}, Active: {u['is_active']})")

db_manager.close_pool()
