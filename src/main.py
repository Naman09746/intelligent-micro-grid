"""
Microgrid Energy Coordination System - Main Application
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from src.config import CORS_ORIGINS
from src.api.routes import router as api_router
from src.data.generator import DataGenerator
from src.data.database import init_database, close_database

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management"""
    logger.info("Starting Microgrid Energy Coordination System...")
    
    # Initialize database
    await init_database()
    
    # Generate initial data if needed
    generator = DataGenerator()
    await generator.ensure_data_exists()
    
    logger.info("System initialized successfully!")
    yield
    
    # Cleanup
    await close_database()
    logger.info("System shutdown complete.")


# Create FastAPI application
app = FastAPI(
    title="Microgrid Energy Coordination System",
    description="""
    Deep-Tech System for Intelligent Energy Coordination in Distributed Microgrids.
    
    Features:
    - Real-time energy monitoring across multiple microgrids
    - AI-powered load and generation forecasting
    - Battery optimization using Model Predictive Control
    - Inter-microgrid energy trading coordination
    - Fault detection and alerting
    """,
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(api_router, prefix="/api")


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "online",
        "system": "Microgrid Energy Coordination System",
        "version": "1.0.0"
    }


@app.get("/health")
async def health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "database": "connected",
        "models": "loaded",
        "microgrids": ["A", "B", "C"]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
