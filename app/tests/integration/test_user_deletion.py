"""
Quick test script to debug user deletion
"""
import sys
from app.database import db_manager
from app.services.admin_service import AdminService
from app.config.settings import settings

def test_delete_user():
    # Initialize database pool
    print("Initializing database pool...")
    db_manager.init_pool(settings.DB_URL)
    # Get all users (non-admin)
    users = db_manager.execute_query(
        "SELECT id, email, role FROM users WHERE role != 'ADMIN'",
        None
    )
    
    print(f"\n=== Found {len(users)} non-admin users ===")
    for user in users:
        print(f"ID: {user[0]}, Email: {user[1]}, Role: {user[2]}")
    
    if not users:
        print("\nNo non-admin users to delete. Create one first.")
        return
    
    # Test deletion on first user
    test_user_id = str(users[0][0])
    test_user_email = users[0][1]
    
    print(f"\n=== Testing delete for user: {test_user_email} ({test_user_id}) ===")
    
    success, error = AdminService.delete_user(test_user_id)
    
    if success:
        print("✅ DELETE SUCCESSFUL")
    else:
        print(f"❌ DELETE FAILED: {error}")
    
    # Verify user was deleted
    check = db_manager.execute_query(
        "SELECT id FROM users WHERE id = %s",
        (test_user_id,)
    )
    
    if not check:
        print("✅ Verified: User was removed from database")
    else:
        print("❌ Error: User still exists in database!")

if __name__ == "__main__":
    try:
        test_delete_user()
    except Exception as e:
        import traceback
        print(f"\n❌ Exception occurred: {e}")
        traceback.print_exc()
