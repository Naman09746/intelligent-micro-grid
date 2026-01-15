"""
Central coordinator for the microgrid energy system
Orchestrates all components: data, ML models, optimization, and trading
"""
import asyncio
import logging
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

from src.config import MICROGRIDS, FORECAST_HORIZON
from src.data.generator import DataGenerator
from src.models.forecaster import LoadForecaster, GenerationForecaster
from src.models.fault_detector import FaultDetector, RealTimeMonitor
from src.optimization.battery_optimizer import BatteryOptimizer
from src.optimization.trading_engine import TradingEngine

logger = logging.getLogger(__name__)


class SystemCoordinator:
    """
    Central coordination system that manages all microgrids.
    
    Responsibilities:
    - Initialize and manage all system components
    - Orchestrate data flow between components
    - Provide unified API for system state
    - Run periodic optimization and trading
    """
    
    def __init__(self):
        self.microgrids = MICROGRIDS
        
        # Data layer
        self.data_generator = DataGenerator()
        
        # ML Models
        self.load_forecasters: Dict[str, LoadForecaster] = {}
        self.solar_forecasters: Dict[str, GenerationForecaster] = {}
        self.wind_forecasters: Dict[str, GenerationForecaster] = {}
        
        # Fault detection
        self.fault_detector = FaultDetector()
        self.monitor = RealTimeMonitor(self.fault_detector)
        
        # Optimization
        self.battery_optimizers: Dict[str, BatteryOptimizer] = {}
        
        # Trading
        self.trading_engine = TradingEngine()
        
        # Current simulation state
        self.current_time: datetime = datetime(2024, 6, 1, 12, 0)
        self.simulation_speed: float = 1.0  # 1.0 = real-time, 60.0 = 1 min = 1 hour
        
        # Cache for current states
        self.current_states: Dict[str, Dict] = {}
        
        self._initialized = False
    
    async def initialize(self):
        """Initialize all system components"""
        if self._initialized:
            return
        
        logger.info("Initializing System Coordinator...")
        
        # Initialize components for each microgrid
        for mg_id, config in self.microgrids.items():
            # Load/create data
            await self.data_generator.generate_microgrid_data(mg_id)
            
            # Create forecasters
            self.load_forecasters[mg_id] = LoadForecaster()
            self.solar_forecasters[mg_id] = GenerationForecaster("solar")
            self.wind_forecasters[mg_id] = GenerationForecaster("wind")
            
            # Create battery optimizer
            self.battery_optimizers[mg_id] = BatteryOptimizer(
                battery_capacity_kwh=config['battery_capacity_kwh']
            )
            
            # Initialize state
            self.current_states[mg_id] = self._get_initial_state(mg_id, config)
        
        # Train models with available data
        await self._train_models()
        
        self._initialized = True
        logger.info("System Coordinator initialized successfully")
    
    def _get_initial_state(self, mg_id: str, config: Dict) -> Dict:
        """Get initial state for a microgrid"""
        return {
            'microgrid_id': mg_id,
            'name': config['name'],
            'location': config['location'],
            'timestamp': self.current_time,
            'load_kw': 15.0,
            'solar_kw': 10.0,
            'wind_kw': 5.0,
            'battery_soc': 50.0,
            'battery_power_kw': 0.0,
            'grid_import_kw': 0.0,
            'grid_export_kw': 0.0,
            'energy_price': 5.0,
            'status': 'normal',
            'health_score': 100.0
        }
    
    async def _train_models(self):
        """Train all ML models"""
        logger.info("Training ML models...")
        
        for mg_id in self.microgrids.keys():
            df = self.data_generator.data_cache.get(mg_id)
            
            if df is not None and len(df) > 168:
                # Train load forecaster
                features, targets = self.data_generator.get_training_data(mg_id, 'load_kw')
                if len(features) > 0:
                    self.load_forecasters[mg_id].train(features, targets, epochs=20)
                
                # Train generation forecasters
                self.solar_forecasters[mg_id].train(df, 'solar_kw')
                self.wind_forecasters[mg_id].train(df, 'wind_kw')
                
                # Train fault detector
                self.fault_detector.train(df, 'fault')
        
        logger.info("Model training complete")
    
    def get_system_status(self) -> Dict:
        """Get overall system status"""
        health_summary = self.monitor.get_summary()
        trading_summary = self.trading_engine.get_trading_summary(hours=24)
        
        total_load = sum(s.get('load_kw', 0) for s in self.current_states.values())
        total_solar = sum(s.get('solar_kw', 0) for s in self.current_states.values())
        total_wind = sum(s.get('wind_kw', 0) for s in self.current_states.values())
        avg_soc = np.mean([s.get('battery_soc', 50) for s in self.current_states.values()])
        
        return {
            'timestamp': self.current_time.isoformat(),
            'status': health_summary['status'],
            'overall_health': health_summary['overall_health'],
            'total_load_kw': total_load,
            'total_solar_kw': total_solar,
            'total_wind_kw': total_wind,
            'total_generation_kw': total_solar + total_wind,
            'average_battery_soc': avg_soc,
            'self_sufficiency': (total_solar + total_wind) / total_load * 100 if total_load > 0 else 100,
            'active_microgrids': len(self.microgrids),
            'recent_trades': trading_summary['total_trades'],
            'trading_volume_kwh': trading_summary['total_energy_kwh']
        }
    
    def get_microgrid_status(self, microgrid_id: str) -> Dict:
        """Get detailed status for a specific microgrid"""
        if microgrid_id not in self.current_states:
            return {'error': f'Microgrid {microgrid_id} not found'}
        
        state = self.current_states[microgrid_id]
        config = self.microgrids.get(microgrid_id, {})
        
        return {
            **state,
            'config': config,
            'net_load': state['load_kw'] - state['solar_kw'] - state['wind_kw'],
            'renewable_fraction': (state['solar_kw'] + state['wind_kw']) / state['load_kw'] * 100
            if state['load_kw'] > 0 else 100
        }
    
    def get_forecasts(self, microgrid_id: str, hours: int = 24) -> Dict:
        """Get forecasts for a microgrid"""
        hours = min(hours, FORECAST_HORIZON)
        
        # Get historical data for prediction
        df = self.data_generator.get_latest_data(microgrid_id, 168)
        
        if len(df) < 48:
            # Not enough data, return simple forecast
            return self._simple_forecast(microgrid_id, hours)
        
        features, _ = self.data_generator.get_training_data(microgrid_id)
        
        # Get load forecast
        load_forecast = self.load_forecasters[microgrid_id].predict(features)
        
        # Generate future timestamps for generation forecast
        future_times = pd.date_range(
            start=self.current_time,
            periods=hours,
            freq='H'
        )
        future_df = pd.DataFrame({'timestamp': future_times})
        
        solar_forecast = self.solar_forecasters[microgrid_id].predict(future_df)
        wind_forecast = self.wind_forecasters[microgrid_id].predict(future_df)
        
        # Price forecast (simple pattern)
        hour_of_day = future_times.hour
        price_pattern = np.array([
            3.5, 3.2, 3.0, 3.0, 3.2, 3.5,  # Night
            4.5, 5.5, 6.0, 5.5, 5.0, 4.5,  # Morning
            4.0, 4.0, 4.2, 4.5, 5.0, 6.5,  # Afternoon
            8.0, 7.5, 6.5, 5.5, 4.5, 4.0   # Evening
        ])
        price_forecast = price_pattern[hour_of_day]
        
        return {
            'microgrid_id': microgrid_id,
            'created_at': datetime.utcnow().isoformat(),
            'horizon_hours': hours,
            'timestamps': [t.isoformat() for t in future_times],
            'load_forecast': load_forecast[:hours].tolist(),
            'solar_forecast': solar_forecast[:hours].tolist(),
            'wind_forecast': wind_forecast[:hours].tolist(),
            'price_forecast': price_forecast.tolist(),
            'net_load_forecast': (load_forecast[:hours] - solar_forecast[:hours] - wind_forecast[:hours]).tolist()
        }
    
    def _simple_forecast(self, microgrid_id: str, hours: int) -> Dict:
        """Simple fallback forecast"""
        state = self.current_states.get(microgrid_id, {})
        
        return {
            'microgrid_id': microgrid_id,
            'horizon_hours': hours,
            'load_forecast': [state.get('load_kw', 15)] * hours,
            'solar_forecast': [state.get('solar_kw', 10)] * hours,
            'wind_forecast': [state.get('wind_kw', 5)] * hours,
            'price_forecast': [state.get('energy_price', 5)] * hours,
            'confidence': 0.5
        }
    
    def get_battery_optimization(self, microgrid_id: str) -> Dict:
        """Get battery optimization recommendations"""
        state = self.current_states.get(microgrid_id, {})
        forecasts = self.get_forecasts(microgrid_id)
        
        optimizer = self.battery_optimizers.get(microgrid_id)
        if not optimizer:
            return {'error': 'Optimizer not found'}
        
        result = optimizer.optimize(
            current_soc=state.get('battery_soc', 50),
            load_forecast=np.array(forecasts['load_forecast']),
            solar_forecast=np.array(forecasts['solar_forecast']),
            wind_forecast=np.array(forecasts['wind_forecast']),
            price_forecast=np.array(forecasts['price_forecast'])
        )
        
        # Add current recommendation
        recommendation = optimizer.get_recommendation(
            current_soc=state.get('battery_soc', 50),
            current_load=state.get('load_kw', 15),
            current_solar=state.get('solar_kw', 10),
            current_wind=state.get('wind_kw', 5),
            current_price=state.get('energy_price', 5),
            next_hour_price=forecasts['price_forecast'][1] if len(forecasts['price_forecast']) > 1 else 5
        )
        
        return {
            'microgrid_id': microgrid_id,
            'current_recommendation': recommendation,
            'optimization': result,
            'timestamps': forecasts.get('timestamps', [])
        }
    
    def get_trading_opportunities(self) -> Dict:
        """Get current trading opportunities"""
        # Calculate balance for all microgrids
        balances = {}
        for mg_id, state in self.current_states.items():
            balance = self.trading_engine.get_microgrid_balance(
                mg_id,
                state.get('load_kw', 0),
                state.get('solar_kw', 0),
                state.get('wind_kw', 0),
                state.get('battery_power_kw', 0)
            )
            balance['energy_price'] = state.get('energy_price', 5)
            balances[mg_id] = balance
        
        opportunities = self.trading_engine.find_opportunities(balances)
        
        return {
            'timestamp': self.current_time.isoformat(),
            'microgrid_balances': balances,
            'opportunities': opportunities,
            'trading_summary': self.trading_engine.get_trading_summary(24)
        }
    
    def get_alerts(self, limit: int = 50) -> List[Dict]:
        """Get recent system alerts"""
        return self.monitor.alert_history[-limit:]
    
    async def step_simulation(self, hours: float = 1.0) -> Dict:
        """Advance simulation by specified hours"""
        # Move time forward
        self.current_time += timedelta(hours=hours)
        
        # Update states for each microgrid
        for mg_id in self.microgrids.keys():
            await self._update_microgrid_state(mg_id)
        
        # Run trading
        balances = {
            mg_id: self.trading_engine.get_microgrid_balance(
                mg_id,
                state.get('load_kw', 0),
                state.get('solar_kw', 0),
                state.get('wind_kw', 0),
                state.get('battery_power_kw', 0)
            ) for mg_id, state in self.current_states.items()
        }
        for mg_id, bal in balances.items():
            bal['energy_price'] = self.current_states[mg_id].get('energy_price', 5)
        
        trades = self.trading_engine.auto_trade(balances)
        
        return {
            'current_time': self.current_time.isoformat(),
            'states': self.current_states,
            'trades_executed': len(trades)
        }
    
    async def _update_microgrid_state(self, mg_id: str):
        """Update state for a single microgrid based on data"""
        df = self.data_generator.data_cache.get(mg_id)
        
        if df is None or len(df) == 0:
            return
        
        # Find closest timestamp in data
        time_diff = abs(pd.to_datetime(df['timestamp']) - self.current_time)
        idx = time_diff.argmin()
        row = df.iloc[idx]
        
        # Update state
        self.current_states[mg_id].update({
            'timestamp': self.current_time,
            'load_kw': float(row.get('load_kw', 15)),
            'solar_kw': float(row.get('solar_kw', 10)),
            'wind_kw': float(row.get('wind_kw', 5)),
            'battery_soc': float(row.get('battery_soc_percent', 50)),
            'battery_power_kw': float(row.get('battery_power_kw', 0)),
            'grid_import_kw': float(row.get('grid_import_kw', 0)),
            'grid_export_kw': float(row.get('grid_export_kw', 0)),
            'energy_price': float(row.get('energy_price', 5))
        })
        
        # Run health check
        check_df = pd.DataFrame([row])
        health_result = self.monitor.update(mg_id, check_df)
        self.current_states[mg_id]['health_score'] = health_result['health_score']
        self.current_states[mg_id]['status'] = health_result['status']


# Global coordinator instance
_coordinator: Optional[SystemCoordinator] = None


def get_coordinator() -> SystemCoordinator:
    """Get or create the system coordinator"""
    global _coordinator
    if _coordinator is None:
        _coordinator = SystemCoordinator()
    return _coordinator
