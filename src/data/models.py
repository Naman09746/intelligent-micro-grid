"""
SQLAlchemy database models for microgrid data
"""
from sqlalchemy import (
    Table, Column, Integer, Float, String, DateTime, Boolean,
    MetaData, ForeignKey, Index
)
from datetime import datetime

metadata = MetaData()

# Microgrid configuration table
microgrids = Table(
    "microgrids",
    metadata,
    Column("id", String(50), primary_key=True),
    Column("name", String(100), nullable=False),
    Column("location", String(200)),
    Column("solar_capacity_kw", Float, default=0),
    Column("wind_capacity_kw", Float, default=0),
    Column("battery_capacity_kwh", Float, default=0),
    Column("max_load_kw", Float, default=0),
    Column("created_at", DateTime, default=datetime.utcnow),
    Column("updated_at", DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
)

# Energy readings table (time series data)
energy_readings = Table(
    "energy_readings",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("microgrid_id", String(50), ForeignKey("microgrids.id"), nullable=False),
    Column("timestamp", DateTime, nullable=False),
    Column("load_kw", Float, nullable=False),
    Column("solar_kw", Float, default=0),
    Column("wind_kw", Float, default=0),
    Column("battery_soc_percent", Float, default=50),
    Column("battery_power_kw", Float, default=0),  # Positive = charging, Negative = discharging
    Column("grid_import_kw", Float, default=0),
    Column("grid_export_kw", Float, default=0),
    Column("energy_price", Float, default=5.0),
    Column("temperature_c", Float),
    Column("cloud_cover_percent", Float),
    Column("wind_speed_ms", Float),
    Index("idx_readings_microgrid_time", "microgrid_id", "timestamp")
)

# Forecasts table
forecasts = Table(
    "forecasts",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("microgrid_id", String(50), ForeignKey("microgrids.id"), nullable=False),
    Column("created_at", DateTime, default=datetime.utcnow),
    Column("forecast_timestamp", DateTime, nullable=False),
    Column("load_forecast_kw", Float),
    Column("solar_forecast_kw", Float),
    Column("wind_forecast_kw", Float),
    Column("price_forecast", Float),
    Column("confidence", Float, default=0.8),
    Index("idx_forecasts_microgrid_time", "microgrid_id", "forecast_timestamp")
)

# Optimization actions table
optimization_actions = Table(
    "optimization_actions",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("microgrid_id", String(50), ForeignKey("microgrids.id"), nullable=False),
    Column("timestamp", DateTime, default=datetime.utcnow),
    Column("action_type", String(50)),  # charge, discharge, trade, curtail
    Column("target_power_kw", Float),
    Column("duration_hours", Float, default=1),
    Column("expected_savings", Float),
    Column("executed", Boolean, default=False),
    Column("actual_savings", Float)
)

# Trading records table
trades = Table(
    "trades",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("timestamp", DateTime, default=datetime.utcnow),
    Column("seller_id", String(50), ForeignKey("microgrids.id"), nullable=False),
    Column("buyer_id", String(50), ForeignKey("microgrids.id"), nullable=False),
    Column("energy_kwh", Float, nullable=False),
    Column("price_per_kwh", Float, nullable=False),
    Column("total_value", Float),
    Column("status", String(20), default="pending"),  # pending, completed, cancelled
    Index("idx_trades_time", "timestamp")
)

# Alerts table
alerts = Table(
    "alerts",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("microgrid_id", String(50), ForeignKey("microgrids.id")),
    Column("timestamp", DateTime, default=datetime.utcnow),
    Column("alert_type", String(50)),  # fault, anomaly, warning, info
    Column("severity", String(20)),  # critical, high, medium, low
    Column("message", String(500)),
    Column("source", String(100)),
    Column("acknowledged", Boolean, default=False),
    Column("resolved", Boolean, default=False),
    Column("resolved_at", DateTime),
    Index("idx_alerts_time", "timestamp")
)
