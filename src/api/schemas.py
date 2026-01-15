"""
Pydantic schemas for API request/response validation
"""
from pydantic import BaseModel, Field
from typing import Dict, List, Optional
from datetime import datetime


# ============== Microgrid Schemas ==============

class MicrogridConfig(BaseModel):
    """Microgrid configuration"""
    name: str
    location: str
    solar_capacity_kw: float
    wind_capacity_kw: float
    battery_capacity_kwh: float
    max_load_kw: float


class MicrogridState(BaseModel):
    """Current state of a microgrid"""
    microgrid_id: str
    name: str
    location: str
    timestamp: datetime
    load_kw: float
    solar_kw: float
    wind_kw: float
    battery_soc: float = Field(ge=0, le=100)
    battery_power_kw: float
    grid_import_kw: float
    grid_export_kw: float
    energy_price: float
    status: str
    health_score: float = Field(ge=0, le=100)


class MicrogridSummary(BaseModel):
    """Summary info for microgrid listing"""
    microgrid_id: str
    name: str
    location: str
    status: str
    health_score: float


# ============== Forecast Schemas ==============

class ForecastRequest(BaseModel):
    """Request for forecasts"""
    hours: int = Field(default=24, ge=1, le=168)


class ForecastResponse(BaseModel):
    """Forecast response"""
    microgrid_id: str
    created_at: datetime
    horizon_hours: int
    timestamps: List[str]
    load_forecast: List[float]
    solar_forecast: List[float]
    wind_forecast: List[float]
    price_forecast: List[float]
    net_load_forecast: Optional[List[float]] = None
    confidence: Optional[float] = None


# ============== Battery Optimization Schemas ==============

class BatteryRecommendation(BaseModel):
    """Immediate battery action recommendation"""
    action: str  # charge, discharge, hold, export, import
    power_kw: float
    reason: str
    current_soc: float
    net_load: float
    current_price: float


class OptimizationResult(BaseModel):
    """Battery optimization result"""
    success: bool
    method: Optional[str] = None
    battery_schedule_kw: List[float]
    soc_trajectory: List[float]
    estimated_savings: float
    horizon_hours: int
    grid_import: Optional[List[float]] = None
    grid_export: Optional[List[float]] = None


class BatteryOptimizationResponse(BaseModel):
    """Full battery optimization response"""
    microgrid_id: str
    current_recommendation: BatteryRecommendation
    optimization: OptimizationResult
    timestamps: List[str]


# ============== Trading Schemas ==============

class MicrogridBalance(BaseModel):
    """Energy balance for a microgrid"""
    microgrid_id: str
    load_kw: float
    generation_kw: float
    battery_power_kw: float
    net_load_kw: float
    surplus_kw: float
    deficit_kw: float
    status: str


class TradeOpportunity(BaseModel):
    """Trading opportunity between microgrids"""
    seller_id: str
    buyer_id: str
    energy_kwh: float
    suggested_price: float
    buyer_savings: float
    seller_revenue: float
    total_benefit: float


class TradeRecord(BaseModel):
    """Completed trade record"""
    id: str
    seller: str
    buyer: str
    energy: float
    price: float
    value: float
    timestamp: str


class TradingSummary(BaseModel):
    """Trading activity summary"""
    period_hours: int
    total_trades: int
    total_energy_kwh: float
    total_value: float
    total_fees: float
    average_price: float
    microgrid_stats: Optional[Dict] = None
    recent_trades: List[TradeRecord] = []


class TradingResponse(BaseModel):
    """Trading opportunities response"""
    timestamp: str
    microgrid_balances: Dict[str, MicrogridBalance]
    opportunities: List[TradeOpportunity]
    trading_summary: TradingSummary


# ============== Alert Schemas ==============

class Alert(BaseModel):
    """System alert"""
    timestamp: Optional[datetime] = None
    microgrid_id: Optional[str] = None
    alert_type: str  # fault, anomaly, warning, info
    severity: str  # critical, high, medium, low
    message: str
    source: Optional[str] = None
    confidence: Optional[float] = None
    acknowledged: bool = False
    resolved: bool = False


class AlertList(BaseModel):
    """List of alerts"""
    total: int
    alerts: List[Alert]


# ============== System Schemas ==============

class SystemStatus(BaseModel):
    """Overall system status"""
    timestamp: str
    status: str
    overall_health: float
    total_load_kw: float
    total_solar_kw: float
    total_wind_kw: float
    total_generation_kw: float
    average_battery_soc: float
    self_sufficiency: float
    active_microgrids: int
    recent_trades: int
    trading_volume_kwh: float


class SimulationStep(BaseModel):
    """Simulation step request"""
    hours: float = Field(default=1.0, ge=0.1, le=24)


class SimulationResponse(BaseModel):
    """Simulation step response"""
    current_time: str
    states: Dict[str, MicrogridState]
    trades_executed: int


# ============== Health Check Schemas ==============

class HealthCheck(BaseModel):
    """Health check response"""
    status: str
    database: str
    models: str
    microgrids: List[str]


class RootResponse(BaseModel):
    """Root endpoint response"""
    status: str
    system: str
    version: str
