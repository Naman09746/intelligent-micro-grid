"""
Configuration settings for the Microgrid Energy Coordination System
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Base paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"

# Ensure directories exist
DATA_DIR.mkdir(exist_ok=True)
MODELS_DIR.mkdir(exist_ok=True)

# Database Configuration
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/microgrid_db"
)

# Microgrid Configuration
MICROGRIDS = {
    "microgrid_A": {
        "name": "Microgrid Alpha",
        "location": "Industrial Zone",
        "solar_capacity_kw": 30.0,
        "wind_capacity_kw": 15.0,
        "battery_capacity_kwh": 100.0,
        "max_load_kw": 50.0
    },
    "microgrid_B": {
        "name": "Microgrid Beta",
        "location": "Commercial District",
        "solar_capacity_kw": 35.0,
        "wind_capacity_kw": 20.0,
        "battery_capacity_kwh": 150.0,
        "max_load_kw": 60.0
    },
    "microgrid_C": {
        "name": "Microgrid Gamma",
        "location": "Residential Area",
        "solar_capacity_kw": 25.0,
        "wind_capacity_kw": 10.0,
        "battery_capacity_kwh": 80.0,
        "max_load_kw": 35.0
    }
}

# Battery Constraints
BATTERY_SOC_MIN = 20.0  # Minimum State of Charge (%)
BATTERY_SOC_MAX = 100.0  # Maximum State of Charge (%)
BATTERY_CHARGE_RATE = 0.2  # Max charge rate per hour (fraction of capacity)
BATTERY_DISCHARGE_RATE = 0.25  # Max discharge rate per hour

# ML Model Configuration
FORECAST_HORIZON = 24  # Hours ahead to forecast
LOOKBACK_WINDOW = 168  # Hours of historical data (1 week)
SEQUENCE_LENGTH = 48  # Sequence length for LSTM

# Training Configuration
TRAIN_TEST_SPLIT = 0.8
VALIDATION_SPLIT = 0.1
EPOCHS = 50
BATCH_SIZE = 32
LEARNING_RATE = 0.001

# Optimization Configuration
OPTIMIZATION_HORIZON = 24  # Hours for MPC optimization
PRICE_THRESHOLD_HIGH = 7.0  # Sell when price above this
PRICE_THRESHOLD_LOW = 4.0  # Buy when price below this

# Trading Configuration
TRADING_FEE_PERCENT = 1.0  # Fee for inter-microgrid trading
MIN_TRADE_KWH = 1.0  # Minimum trade size

# API Configuration
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))
CORS_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:5173",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:5173",
]
