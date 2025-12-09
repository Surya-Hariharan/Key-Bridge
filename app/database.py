"""
Database configuration and connection management
"""

import os
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import NullPool

from .config import settings
from .models import Base


class DatabaseManager:
    """Manages database connections and sessions"""
    
    def __init__(self):
        self.engine = None
        self.async_session_factory = None
        
    def init_db(self):
        """Initialize database engine and session factory"""
        self.engine = create_async_engine(
            settings.database_url,
            echo=settings.app_env == "development",
            poolclass=NullPool if settings.app_env == "test" else None,
            pool_pre_ping=True,
            pool_recycle=3600,
        )
        
        self.async_session_factory = async_sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False
        )
    
    async def create_tables(self):
        """Create all database tables"""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    
    async def drop_tables(self):
        """Drop all database tables (for testing)"""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
    
    async def close(self):
        """Close database connections"""
        if self.engine:
            await self.engine.dispose()


# Global database manager instance
db_manager = DatabaseManager()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency to get database session.
    
    Yields:
        AsyncSession: Database session
    """
    if not db_manager.async_session_factory:
        db_manager.init_db()
    
    async with db_manager.async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_database():
    """Initialize database on startup"""
    db_manager.init_db()
    
    # Create tables if they don't exist
    try:
        await db_manager.create_tables()
    except Exception as e:
        print(f"Error creating tables: {e}")
        raise


async def close_database():
    """Close database connections on shutdown"""
    await db_manager.close()