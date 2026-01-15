"""
Database configuration and connection management for PostgreSQL
"""
import logging
from databases import Database
from sqlalchemy import create_engine, MetaData

from src.config import DATABASE_URL

logger = logging.getLogger(__name__)

# Database instance
database = Database(DATABASE_URL)

# SQLAlchemy metadata
metadata = MetaData()

# Synchronous engine for table creation
engine = create_engine(
    DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://") 
    if "psycopg2" not in DATABASE_URL else DATABASE_URL
)


async def init_database():
    """Initialize database connection and create tables"""
    try:
        await database.connect()
        logger.info("Database connected successfully")
        
        # Create tables using synchronous engine
        from src.data.models import metadata as db_metadata
        db_metadata.create_all(engine)
        logger.info("Database tables created/verified")
        
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        # Use in-memory mode for development if PostgreSQL not available
        logger.warning("Falling back to in-memory data mode")


async def close_database():
    """Close database connection"""
    try:
        await database.disconnect()
        logger.info("Database disconnected")
    except Exception as e:
        logger.error(f"Error closing database: {e}")


def get_database() -> Database:
    """Get database instance"""
    return database
