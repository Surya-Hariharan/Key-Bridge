"""
Run database migration for pending_registrations table
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import db_manager

def run_migration():
    """Run the pending_registrations table migration"""
    try:
        # Read SQL file
        sql_file = 'sql/schema/01a_create_pending_registrations.sql'
        with open(sql_file, 'r') as f:
            sql_script = f.read()
        
        # Execute migration
        with db_manager.get_cursor() as cursor:
            cursor.execute(sql_script)
        
        print("✓ Migration completed successfully!")
        print("✓ pending_registrations table created")
        print("✓ cleanup_expired_pending_registrations() function created")
        return True
        
    except Exception as e:
        print(f"✗ Migration failed: {str(e)}")
        return False

if __name__ == '__main__':
    success = run_migration()
    sys.exit(0 if success else 1)
