"""
FastAPI routes for the Microgrid Energy Coordination System
"""
from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
import logging

from src.api.schemas import (
    MicrogridSummary, MicrogridState, ForecastResponse,
    BatteryOptimizationResponse, TradingResponse,
    Alert, AlertList, SystemStatus, SimulationStep, SimulationResponse
)
from src.optimization.coordinator import get_coordinator
from src.config import MICROGRIDS

logger = logging.getLogger(__name__)

router = APIRouter()


# ============== System Endpoints ==============

@router.get("/status", response_model=SystemStatus, tags=["System"])
async def get_system_status():
    """Get overall system status and health"""
    coordinator = get_coordinator()
    
    if not coordinator._initialized:
        await coordinator.initialize()
    
    return coordinator.get_system_status()


@router.post("/simulation/step", response_model=SimulationResponse, tags=["System"])
async def step_simulation(request: SimulationStep):
    """
    Advance the simulation by specified hours.
    Updates all microgrid states and runs trading.
    """
    coordinator = get_coordinator()
    
    if not coordinator._initialized:
        await coordinator.initialize()
    
    result = await coordinator.step_simulation(request.hours)
    return result


@router.post("/simulation/reset", tags=["System"])
async def reset_simulation():
    """Reset simulation to initial state"""
    coordinator = get_coordinator()
    coordinator.current_time = coordinator.current_time.replace(
        month=1, day=1, hour=0, minute=0
    )
    
    for mg_id in MICROGRIDS.keys():
        await coordinator._update_microgrid_state(mg_id)
    
    return {"status": "reset", "current_time": coordinator.current_time.isoformat()}


# ============== Microgrid Endpoints ==============

@router.get("/microgrids", response_model=List[MicrogridSummary], tags=["Microgrids"])
async def list_microgrids():
    """List all microgrids with summary info"""
    coordinator = get_coordinator()
    
    if not coordinator._initialized:
        await coordinator.initialize()
    
    summaries = []
    for mg_id, config in MICROGRIDS.items():
        state = coordinator.current_states.get(mg_id, {})
        summaries.append(MicrogridSummary(
            microgrid_id=mg_id,
            name=config['name'],
            location=config['location'],
            status=state.get('status', 'unknown'),
            health_score=state.get('health_score', 100)
        ))
    
    return summaries


@router.get("/microgrids/{microgrid_id}", tags=["Microgrids"])
async def get_microgrid(microgrid_id: str):
    """Get detailed status for a specific microgrid"""
    if microgrid_id not in MICROGRIDS:
        raise HTTPException(status_code=404, detail=f"Microgrid {microgrid_id} not found")
    
    coordinator = get_coordinator()
    
    if not coordinator._initialized:
        await coordinator.initialize()
    
    return coordinator.get_microgrid_status(microgrid_id)


@router.get("/microgrids/{microgrid_id}/history", tags=["Microgrids"])
async def get_microgrid_history(
    microgrid_id: str,
    hours: int = Query(default=24, ge=1, le=168)
):
    """Get historical data for a microgrid"""
    if microgrid_id not in MICROGRIDS:
        raise HTTPException(status_code=404, detail=f"Microgrid {microgrid_id} not found")
    
    coordinator = get_coordinator()
    
    if not coordinator._initialized:
        await coordinator.initialize()
    
    df = coordinator.data_generator.get_latest_data(microgrid_id, hours)
    
    if df.empty:
        return {"error": "No data available", "microgrid_id": microgrid_id}
    
    return {
        "microgrid_id": microgrid_id,
        "hours": hours,
        "records": len(df),
        "data": df.to_dict(orient='records')
    }


# ============== Forecast Endpoints ==============

@router.get("/microgrids/{microgrid_id}/forecast", response_model=ForecastResponse, tags=["Forecasts"])
async def get_forecast(
    microgrid_id: str,
    hours: int = Query(default=24, ge=1, le=168)
):
    """Get load and generation forecasts for a microgrid"""
    if microgrid_id not in MICROGRIDS:
        raise HTTPException(status_code=404, detail=f"Microgrid {microgrid_id} not found")
    
    coordinator = get_coordinator()
    
    if not coordinator._initialized:
        await coordinator.initialize()
    
    forecasts = coordinator.get_forecasts(microgrid_id, hours)
    forecasts['created_at'] = coordinator.current_time.isoformat()
    
    return forecasts


@router.get("/forecasts/all", tags=["Forecasts"])
async def get_all_forecasts(hours: int = Query(default=24, ge=1, le=48)):
    """Get forecasts for all microgrids"""
    coordinator = get_coordinator()
    
    if not coordinator._initialized:
        await coordinator.initialize()
    
    all_forecasts = {}
    for mg_id in MICROGRIDS.keys():
        all_forecasts[mg_id] = coordinator.get_forecasts(mg_id, hours)
    
    return all_forecasts


# ============== Battery Optimization Endpoints ==============

@router.get(
    "/microgrids/{microgrid_id}/battery/optimization",
    response_model=BatteryOptimizationResponse,
    tags=["Battery"]
)
async def get_battery_optimization(microgrid_id: str):
    """Get battery optimization recommendations"""
    if microgrid_id not in MICROGRIDS:
        raise HTTPException(status_code=404, detail=f"Microgrid {microgrid_id} not found")
    
    coordinator = get_coordinator()
    
    if not coordinator._initialized:
        await coordinator.initialize()
    
    return coordinator.get_battery_optimization(microgrid_id)


@router.get("/battery/all", tags=["Battery"])
async def get_all_battery_status():
    """Get battery status for all microgrids"""
    coordinator = get_coordinator()
    
    if not coordinator._initialized:
        await coordinator.initialize()
    
    battery_status = {}
    for mg_id in MICROGRIDS.keys():
        state = coordinator.current_states.get(mg_id, {})
        config = MICROGRIDS[mg_id]
        
        battery_status[mg_id] = {
            'microgrid_id': mg_id,
            'name': config['name'],
            'soc': state.get('battery_soc', 50),
            'capacity_kwh': config['battery_capacity_kwh'],
            'power_kw': state.get('battery_power_kw', 0),
            'status': 'charging' if state.get('battery_power_kw', 0) > 0 
                      else 'discharging' if state.get('battery_power_kw', 0) < 0 
                      else 'idle'
        }
    
    return battery_status


# ============== Trading Endpoints ==============

@router.get("/trading/opportunities", response_model=TradingResponse, tags=["Trading"])
async def get_trading_opportunities():
    """Get current trading opportunities between microgrids"""
    coordinator = get_coordinator()
    
    if not coordinator._initialized:
        await coordinator.initialize()
    
    return coordinator.get_trading_opportunities()


@router.post("/trading/execute", tags=["Trading"])
async def execute_trades():
    """Execute optimal trades based on current opportunities"""
    coordinator = get_coordinator()
    
    if not coordinator._initialized:
        await coordinator.initialize()
    
    # Get balances
    balances = {}
    for mg_id, state in coordinator.current_states.items():
        balance = coordinator.trading_engine.get_microgrid_balance(
            mg_id,
            state.get('load_kw', 0),
            state.get('solar_kw', 0),
            state.get('wind_kw', 0),
            state.get('battery_power_kw', 0)
        )
        balance['energy_price'] = state.get('energy_price', 5)
        balances[mg_id] = balance
    
    # Execute trades
    trades = coordinator.trading_engine.auto_trade(balances)
    
    return {
        "trades_executed": len(trades),
        "trades": [
            {
                "id": t.id,
                "seller": t.seller_id,
                "buyer": t.buyer_id,
                "energy_kwh": t.energy_kwh,
                "price": t.price_per_kwh,
                "value": t.total_value
            }
            for t in trades
        ]
    }


@router.get("/trading/history", tags=["Trading"])
async def get_trading_history(hours: int = Query(default=24, ge=1, le=168)):
    """Get trading history and summary"""
    coordinator = get_coordinator()
    
    if not coordinator._initialized:
        await coordinator.initialize()
    
    return coordinator.trading_engine.get_trading_summary(hours)


# ============== Alert Endpoints ==============

@router.get("/alerts", response_model=AlertList, tags=["Alerts"])
async def get_alerts(
    limit: int = Query(default=50, ge=1, le=500),
    severity: Optional[str] = None
):
    """Get system alerts"""
    coordinator = get_coordinator()
    
    if not coordinator._initialized:
        await coordinator.initialize()
    
    alerts = coordinator.get_alerts(limit)
    
    if severity:
        alerts = [a for a in alerts if a.get('severity') == severity]
    
    return AlertList(total=len(alerts), alerts=alerts)


@router.get("/alerts/summary", tags=["Alerts"])
async def get_alert_summary():
    """Get alert summary by severity"""
    coordinator = get_coordinator()
    
    if not coordinator._initialized:
        await coordinator.initialize()
    
    alerts = coordinator.get_alerts(100)
    
    summary = {
        'critical': sum(1 for a in alerts if a.get('severity') == 'critical'),
        'high': sum(1 for a in alerts if a.get('severity') == 'high'),
        'medium': sum(1 for a in alerts if a.get('severity') == 'medium'),
        'low': sum(1 for a in alerts if a.get('severity') == 'low'),
        'total': len(alerts)
    }
    
    return summary


# ============== Analytics Endpoints ==============

@router.get("/analytics/energy-flow", tags=["Analytics"])
async def get_energy_flow():
    """Get current energy flow across all microgrids"""
    coordinator = get_coordinator()
    
    if not coordinator._initialized:
        await coordinator.initialize()
    
    flows = []
    for mg_id, state in coordinator.current_states.items():
        config = MICROGRIDS[mg_id]
        
        flows.append({
            'microgrid_id': mg_id,
            'name': config['name'],
            'solar_kw': state.get('solar_kw', 0),
            'wind_kw': state.get('wind_kw', 0),
            'load_kw': state.get('load_kw', 0),
            'battery_power_kw': state.get('battery_power_kw', 0),
            'grid_import_kw': state.get('grid_import_kw', 0),
            'grid_export_kw': state.get('grid_export_kw', 0),
            'net_position': (
                state.get('solar_kw', 0) + 
                state.get('wind_kw', 0) - 
                state.get('load_kw', 0)
            )
        })
    
    return {
        'timestamp': coordinator.current_time.isoformat(),
        'microgrids': flows,
        'totals': {
            'solar_kw': sum(f['solar_kw'] for f in flows),
            'wind_kw': sum(f['wind_kw'] for f in flows),
            'load_kw': sum(f['load_kw'] for f in flows),
            'net_position': sum(f['net_position'] for f in flows)
        }
    }


@router.get("/analytics/costs", tags=["Analytics"])
async def get_cost_analytics():
    """Get cost analytics and savings"""
    coordinator = get_coordinator()
    
    if not coordinator._initialized:
        await coordinator.initialize()
    
    trading_summary = coordinator.trading_engine.get_trading_summary(24)
    
    analytics = {
        'period_hours': 24,
        'trading_savings': trading_summary['total_value'],
        'microgrids': {}
    }
    
    for mg_id, state in coordinator.current_states.items():
        price = state.get('energy_price', 5)
        load = state.get('load_kw', 0)
        solar = state.get('solar_kw', 0)
        wind = state.get('wind_kw', 0)
        
        # Estimate hourly costs
        renewable_value = (solar + wind) * price
        import_cost = state.get('grid_import_kw', 0) * price
        
        analytics['microgrids'][mg_id] = {
            'current_price': price,
            'renewable_savings': renewable_value,
            'grid_import_cost': import_cost,
            'self_sufficiency': (solar + wind) / load * 100 if load > 0 else 100
        }
    
    return analytics
