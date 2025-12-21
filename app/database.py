"""
PostgreSQL connection manager using psycopg2 connection pooling
NO SQLAlchemy - raw SQL only
"""

import os
import structlog
from contextlib import contextmanager
from typing import Optional
import psycopg2
from psycopg2 import pool
from psycopg2.extras import RealDictCursor

logger = structlog.get_logger(__name__)


class DatabaseManager:
    """Manages PostgreSQL connections with connection pooling"""
    
    def __init__(self):
        self.connection_pool: Optional[pool.SimpleConnectionPool] = None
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
            self.connection_pool = pool.SimpleConnectionPool(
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
            logger.error("Failed to initialize database pool", error=str(e))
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
            logger.error("Failed to get connection from pool", error=str(e))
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
            logger.error("Failed to return connection to pool", error=str(e))
    
    @contextmanager
    def get_cursor(self, cursor_factory=RealDictCursor):
        """
        Context manager for database operations.
        Automatically handles connection and cursor lifecycle.
        
        Args:
            cursor_factory: Cursor factory (default: RealDictCursor for dict results)
            
        Yields:
            Database cursor
            
        Example:
            with db_manager.get_cursor() as cursor:
                cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))
                user = cursor.fetchone()
        """
        conn = None
        cursor = None
        
        try:
            conn = self.get_connection()
            cursor = conn.cursor(cursor_factory=cursor_factory)
            yield cursor
            conn.commit()
            
        except Exception as e:
            if conn:
                conn.rollback()
            logger.error("Database operation failed", error=str(e))
            raise
            
        finally:
            if cursor:
                cursor.close()
            if conn:
                self.put_connection(conn)
    
    def close_pool(self):
        """Close all connections in the pool."""
        if self.connection_pool:
            try:
                self.connection_pool.closeall()
                self._initialized = False
                logger.info("Database connection pool closed")
            except Exception as e:
                logger.error("Error closing connection pool", error=str(e))
    
    def health_check(self) -> dict:
        """
        Test database connectivity and return status.
        
        Returns:
            dict with status and optional error message
        """
        try:
            with self.get_cursor() as cursor:
                cursor.execute("SELECT 1 as health_check")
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
            logger.error("Database health check failed", error=str(e))
            return {
                "status": "unhealthy",
                "database": "connection_failed",
                "error": str(e)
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
            logger.error("Query execution failed", error=str(e), query=query)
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
            logger.error("Update execution failed", error=str(e), query=query)
            raise
            
        finally:
            if cursor:
                cursor.close()
            if conn:
                self.put_connection(conn)


# Global database manager instance
db_manager = DatabaseManager()