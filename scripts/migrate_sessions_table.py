"""
Database migration script to add missing columns to sessions table
"""
import sys
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv('config/dev.env')

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import db_manager
import structlog

logger = structlog.get_logger(__name__)

def run_migration():
    """Add missing columns to sessions table"""
    try:
        # Initialize database connection
        db_url = os.getenv('DB_URL')
        db_manager.init_pool(db_url)
        
        migration_sql = """
        -- Add missing columns to sessions table
        ALTER TABLE sessions 
        ADD COLUMN IF NOT EXISTS sender_email VARCHAR(255),
        ADD COLUMN IF NOT EXISTS file_name VARCHAR(500),
        ADD COLUMN IF NOT EXISTS file_size BIGINT,
        ADD COLUMN IF NOT EXISTS approach VARCHAR(20) DEFAULT 'oob',
        ADD COLUMN IF NOT EXISTS metadata JSONB;
        
        -- Update existing rows to populate sender_email from users table
        UPDATE sessions s
        SET sender_email = u.email
        FROM users u
        WHERE s.sender_id = u.id AND s.sender_email IS NULL;
        """
        
        with db_manager.get_cursor() as cursor:
            logger.info("Running migration to add missing columns...")
            cursor.execute(migration_sql)
            logger.info("Migration completed successfully!")
            
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        raise
    finally:
        # Clean up
        db_manager.close_pool()

if __name__ == "__main__":
    logger.info("Starting database migration...")
    run_migration()
    logger.info("Migration completed!")
