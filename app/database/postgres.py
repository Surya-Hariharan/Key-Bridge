"""
PostgreSQL connection manager using psycopg2 connection pooling
NO SQLAlchemy - raw SQL only
"""

import os
import structlog
from contextlib import contextmanager
from typing import Optional
import psycopg2
from psycopg2 import sql
from psycopg2 import pool
from psycopg2.extras import RealDictCursor

logger = structlog.get_logger(__name__)


class DatabaseManager:
    """Manages PostgreSQL connections with connection pooling"""
    
    def __init__(self):
        self.connection_pool: Optional[pool.ThreadedConnectionPool] = None
        self._initialized = False
        
    def init_pool(
        self, 
        database_url: str,
        min_connections: int = 1,
        max_connections: int = 10
    ):
        """
        Initialize the connection pool.
        
        Args:
            database_url: PostgreSQL connection URL
            min_connections: Minimum number of connections in pool
            max_connections: Maximum number of connections in pool
        """
        if self._initialized:
            logger.warning("Database pool already initialized")
            return
            
        try:
            # Parse database URL (format: postgresql://user:pass@host:port/dbname)
            # psycopg2 expects this format
            self.connection_pool = pool.ThreadedConnectionPool(
                min_connections,
                max_connections,
                database_url
            )
            
            self._initialized = True
            logger.info(
                "Database connection pool initialized",
                min_connections=min_connections,
                max_connections=max_connections
            )
            
            # Test connection
            conn = self.get_connection()
            if conn:
                self.put_connection(conn)
                logger.info("Database connectivity test successful")
                
        except Exception as e:
            logger.error("Failed to initialize database pool", error_type=type(e).__name__)
            raise
    
    def get_connection(self):
        """
        Get a connection from the pool.
        
        Returns:
            psycopg2 connection object
        """
        if not self._initialized or self.connection_pool is None:
            raise RuntimeError("Database pool not initialized")
            
        try:
            conn = self.connection_pool.getconn()
            if conn:
                logger.debug("Connection retrieved from pool")
            return conn
        except pool.PoolError as e:
            logger.error("Failed to get connection from pool", error_type=type(e).__name__)
            raise
    
    def put_connection(self, conn):
        """
        Return a connection to the pool.
        
        Args:
            conn: psycopg2 connection object to return
        """
        if not self._initialized or self.connection_pool is None:
            logger.warning("Attempting to return connection to uninitialized pool")
            return
            
        try:
            self.connection_pool.putconn(conn)
            logger.debug("Connection returned to pool")
        except pool.PoolError as e:
            logger.error("Failed to return connection to pool", error_type=type(e).__name__)
    
    @contextmanager
    def get_cursor(self, cursor_factory=RealDictCursor):
        """
        Context manager for database operations.
        Automatically handles connection and cursor lifecycle with ACID guarantees.
        
        Args:
            cursor_factory: Cursor factory (default: RealDictCursor for dict results)
            
        Yields:
            Database cursor
            
        Example:
            with db_manager.get_cursor() as cursor:
                cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))
                user = cursor.fetchone()
        
        ACID Properties:
        - Atomicity: All operations commit together or rollback on error
        - Consistency: Database constraints enforced, rollback on violation
        - Isolation: READ COMMITTED isolation level prevents dirty reads
        - Durability: Committed transactions persisted to disk
        """
        conn = None
        cursor = None
        
        try:
            conn = self.get_connection()
            
            # Set isolation level for ACID compliance
            # READ COMMITTED: Prevents dirty reads, allows non-repeatable reads
            conn.set_isolation_level(psycopg2.extensions.ISOLATION_LEVEL_READ_COMMITTED)
            
            cursor = conn.cursor(cursor_factory=cursor_factory)
            yield cursor
            
            # Atomicity & Durability: Commit all operations together
            conn.commit()
            logger.debug("Transaction committed successfully")
            
        except Exception as e:
            # Atomicity: Rollback all operations on any error
            if conn:
                conn.rollback()
                logger.warning("Transaction rolled back due to error", error_type=type(e).__name__)
            logger.error("Database operation failed", error_type=type(e).__name__)
            raise
            
        finally:
            if cursor:
                cursor.close()
            if conn:
                self.put_connection(conn)
    
    @contextmanager
    def transaction(self, isolation_level=None, cursor_factory=RealDictCursor):
        """
        Advanced transaction context manager with explicit isolation level control.
        Provides stronger ACID guarantees for critical operations.
        
        Args:
            isolation_level: PostgreSQL isolation level:
                - ISOLATION_LEVEL_READ_UNCOMMITTED (weakest)
                - ISOLATION_LEVEL_READ_COMMITTED (default - prevents dirty reads)
                - ISOLATION_LEVEL_REPEATABLE_READ (prevents non-repeatable reads)
                - ISOLATION_LEVEL_SERIALIZABLE (strongest - full isolation)
            cursor_factory: Cursor factory
            
        Yields:
            Database cursor within a transaction
            
        Example:
            # Critical financial operation with SERIALIZABLE isolation
            with db_manager.transaction(psycopg2.extensions.ISOLATION_LEVEL_SERIALIZABLE) as cursor:
                cursor.execute("UPDATE accounts SET balance = balance - %s WHERE id = %s", (100, sender_id))
                cursor.execute("UPDATE accounts SET balance = balance + %s WHERE id = %s", (100, receiver_id))
                # Both updates commit atomically or rollback together
        """
        conn = None
        cursor = None
        
        try:
            conn = self.get_connection()
            
            # Set isolation level if specified, otherwise use default (READ COMMITTED)
            if isolation_level is not None:
                conn.set_isolation_level(isolation_level)
                logger.debug(f"Transaction started with isolation level: {isolation_level}")
            else:
                conn.set_isolation_level(psycopg2.extensions.ISOLATION_LEVEL_READ_COMMITTED)
            
            cursor = conn.cursor(cursor_factory=cursor_factory)
            
            # Begin explicit transaction
            cursor.execute("BEGIN")
            
            yield cursor
            
            # Commit transaction - ensures durability
            cursor.execute("COMMIT")
            logger.debug("Transaction committed with ACID guarantees")
            
        except Exception as e:
            # Rollback on any error - ensures atomicity
            if cursor:
                try:
                    cursor.execute("ROLLBACK")
                    logger.warning("Transaction rolled back", error_type=type(e).__name__)
                except:
                    pass
            logger.error("Transaction failed", error_type=type(e).__name__)
            raise
            
        finally:
            if cursor:
                cursor.close()
            if conn:
                self.put_connection(conn)
    
    @contextmanager
    def savepoint(self, cursor, savepoint_name="sp1"):
        """
        Create a savepoint for nested transaction control.
        Allows partial rollback within a larger transaction.
        
        Args:
            cursor: Active database cursor
            savepoint_name: Name of the savepoint
            
        Yields:
            None
            
        Example:
            with db_manager.get_cursor() as cursor:
                cursor.execute("INSERT INTO users ...")
                
                # Try optional operation with savepoint
                with db_manager.savepoint(cursor, "optional_insert"):
                    cursor.execute("INSERT INTO audit_log ...")  # May fail
                
                # Main transaction continues even if savepoint rolled back
        """
        try:
            cursor.execute(sql.SQL("SAVEPOINT {}").format(sql.Identifier(savepoint_name)))
            yield
            cursor.execute(sql.SQL("RELEASE SAVEPOINT {}").format(sql.Identifier(savepoint_name)))
        except Exception as e:
            cursor.execute(sql.SQL("ROLLBACK TO SAVEPOINT {}").format(sql.Identifier(savepoint_name)))
            logger.warning(f"Rolled back to savepoint {savepoint_name}", error_type=type(e).__name__)
            raise
    
    def close_pool(self):
        """Close all connections in the pool."""
        if self._initialized and self.connection_pool:
            try:
                self.connection_pool.closeall()
                self.connection_pool = None
                self._initialized = False
                logger.info("Database connection pool closed")
            except Exception as e:
                logger.error("Error closing connection pool", error_type=type(e).__name__)
    
    def health_check(self) -> dict:
        """
        Test database connectivity and return status.
        
        Returns:
            dict with status and optional error message
        """
        try:
            with self.get_cursor() as cursor:
                cursor.execute("""SELECT CASE WHEN to_regclass('file_download_grants') IS NOT NULL
                                      AND to_regclass('registration_challenges') IS NOT NULL
                                      AND to_regclass('transfer_email_outbox') IS NOT NULL
                                      AND to_regclass('password_reset_challenges') IS NOT NULL
                                      AND EXISTS (SELECT 1 FROM information_schema.columns
                                                  WHERE table_schema = 'public'
                                                    AND table_name = 'encrypted_files'
                                                    AND column_name = 'bind_content_to_file')
                                      AND EXISTS (SELECT 1 FROM information_schema.columns
                                                  WHERE table_schema = 'public'
                                                    AND table_name = 'sessions'
                                                    AND column_name = 'note_ciphertext')
                                      THEN 1 ELSE 0 END AS health_check""")
                result = cursor.fetchone()
                
                if result and result.get('health_check') == 1:
                    return {
                        "status": "healthy",
                        "database": "connected"
                    }
                else:
                    return {
                        "status": "unhealthy",
                        "database": "unexpected_response"
                    }
                    
        except Exception as e:
            logger.error("Database health check failed", error_type=type(e).__name__)
            return {
                "status": "unhealthy",
                "database": "connection_failed",
            }
    
    def execute_query(self, query: str, params: tuple = None):
        """
        Execute a SELECT query and return results as tuples.
        
        Args:
            query: SQL query string
            params: Query parameters tuple
            
        Returns:
            List of tuples containing query results
        """
        conn = None
        cursor = None
        
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(query, params)
            results = cursor.fetchall()
            return results
            
        except Exception as e:
            if conn:
                conn.rollback()
            logger.error("Query execution failed", error_type=type(e).__name__)
            raise
            
        finally:
            if cursor:
                cursor.close()
            if conn:
                self.put_connection(conn)
    
    def execute_update(self, query: str, params: tuple = None):
        """
        Execute an INSERT, UPDATE, or DELETE query.
        
        Args:
            query: SQL query string
            params: Query parameters tuple
            
        Returns:
            Number of rows affected
        """
        conn = None
        cursor = None
        
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(query, params)
            affected_rows = cursor.rowcount
            conn.commit()
            return affected_rows
            
        except Exception as e:
            if conn:
                conn.rollback()
            logger.error("Update execution failed", error_type=type(e).__name__)
            raise
            
        finally:
            if cursor:
                cursor.close()
            if conn:
                self.put_connection(conn)


# Global database manager instance
db_manager = DatabaseManager()
