"""
Battery optimization using Model Predictive Control (MPC)
Optimizes battery charge/discharge to minimize costs while meeting demand
"""
import numpy as np
from typing import Dict, List, Tuple, Optional
from scipy.optimize import minimize, LinearConstraint
import logging

from src.config import (
    BATTERY_SOC_MIN, BATTERY_SOC_MAX, 
    BATTERY_CHARGE_RATE, BATTERY_DISCHARGE_RATE,
    OPTIMIZATION_HORIZON
)

logger = logging.getLogger(__name__)


class BatteryOptimizer:
    """
    Model Predictive Control (MPC) optimizer for battery management.
    
    Objective: Minimize total energy cost while meeting load demand
    - Charge when prices are low & generation exceeds load
    - Discharge when prices are high & load exceeds generation
    
    Constraints:
    - SOC limits (20% - 100%)
    - Charge/discharge rate limits
    - Energy balance
    """
    
    def __init__(
        self,
        battery_capacity_kwh: float = 100.0,
        soc_min: float = BATTERY_SOC_MIN,
        soc_max: float = BATTERY_SOC_MAX,
        charge_rate: float = BATTERY_CHARGE_RATE,
        discharge_rate: float = BATTERY_DISCHARGE_RATE,
        efficiency: float = 0.95,
        horizon: int = OPTIMIZATION_HORIZON
    ):
        self.capacity = battery_capacity_kwh
        self.soc_min = soc_min
        self.soc_max = soc_max
        self.max_charge = self.capacity * charge_rate  # kW
        self.max_discharge = self.capacity * discharge_rate  # kW
        self.efficiency = efficiency
        self.horizon = horizon
    
    def optimize(
        self,
        current_soc: float,
        load_forecast: np.ndarray,
        solar_forecast: np.ndarray,
        wind_forecast: np.ndarray,
        price_forecast: np.ndarray,
        grid_available: bool = True
    ) -> Dict:
        """
        Run MPC optimization for battery dispatch.
        
        Returns optimal battery power schedule (positive=charge, negative=discharge)
        """
        n = min(len(load_forecast), self.horizon)
        
        # Net load (demand - generation)
        net_load = load_forecast[:n] - solar_forecast[:n] - wind_forecast[:n]
        
        # Initial guess: simple rule-based
        x0 = self._rule_based_schedule(current_soc, net_load, price_forecast[:n])
        
        try:
            result = self._run_optimization(
                current_soc, net_load, price_forecast[:n], x0
            )
            
            if result.success:
                battery_schedule = result.x
                
                # Calculate metrics
                soc_trajectory = self._calculate_soc(current_soc, battery_schedule)
                cost_savings = self._estimate_savings(
                    battery_schedule, net_load, price_forecast[:n]
                )
                
                return {
                    'success': True,
                    'battery_schedule_kw': battery_schedule.tolist(),
                    'soc_trajectory': soc_trajectory.tolist(),
                    'estimated_savings': float(cost_savings),
                    'grid_import': self._calculate_grid_import(
                        battery_schedule, net_load
                    ).tolist(),
                    'grid_export': self._calculate_grid_export(
                        battery_schedule, net_load
                    ).tolist(),
                    'horizon_hours': n
                }
            else:
                logger.warning(f"Optimization did not converge: {result.message}")
                return self._fallback_schedule(current_soc, net_load, price_forecast[:n])
                
        except Exception as e:
            logger.error(f"Optimization error: {e}")
            return self._fallback_schedule(current_soc, net_load, price_forecast[:n])
    
    def _run_optimization(
        self,
        initial_soc: float,
        net_load: np.ndarray,
        prices: np.ndarray,
        x0: np.ndarray
    ):
        """Run the actual optimization"""
        n = len(net_load)
        
        def objective(x):
            """Minimize total cost = grid_import * price - grid_export * price * 0.8"""
            battery_power = x
            grid_import = np.maximum(0, net_load + battery_power)
            grid_export = np.maximum(0, -(net_load + battery_power))
            
            import_cost = np.sum(grid_import * prices)
            export_revenue = np.sum(grid_export * prices * 0.8)  # 80% of import price
            
            # Add penalty for deep discharge
            soc = self._calculate_soc(initial_soc, battery_power)
            low_soc_penalty = np.sum(np.maximum(0, 30 - soc) ** 2) * 0.1
            
            return import_cost - export_revenue + low_soc_penalty
        
        # Bounds: -max_discharge to +max_charge
        bounds = [(-self.max_discharge, self.max_charge)] * n
        
        # SOC constraints
        def soc_constraint(x):
            soc = self._calculate_soc(initial_soc, x)
            violations = []
            for s in soc:
                if s < self.soc_min:
                    violations.append(s - self.soc_min)
                elif s > self.soc_max:
                    violations.append(self.soc_max - s)
                else:
                    violations.append(0)
            return np.array(violations)
        
        constraints = {'type': 'ineq', 'fun': lambda x: soc_constraint(x) + 0.01}
        
        result = minimize(
            objective,
            x0,
            method='SLSQP',
            bounds=bounds,
            constraints=constraints,
            options={'maxiter': 100}
        )
        
        return result
    
    def _rule_based_schedule(
        self,
        initial_soc: float,
        net_load: np.ndarray,
        prices: np.ndarray
    ) -> np.ndarray:
        """Generate initial schedule using simple rules"""
        n = len(net_load)
        schedule = np.zeros(n)
        soc = initial_soc
        
        # Calculate price thresholds
        price_mean = np.mean(prices)
        price_std = np.std(prices)
        low_threshold = price_mean - 0.5 * price_std
        high_threshold = price_mean + 0.5 * price_std
        
        for i in range(n):
            if prices[i] < low_threshold and net_load[i] < 0:
                # Low price + surplus: charge
                charge_room = (self.soc_max - soc) * self.capacity / 100
                charge_power = min(
                    self.max_charge,
                    charge_room,
                    abs(net_load[i])
                )
                schedule[i] = charge_power
                soc += (charge_power * self.efficiency / self.capacity) * 100
                
            elif prices[i] > high_threshold and net_load[i] > 0:
                # High price + deficit: discharge
                discharge_room = (soc - self.soc_min) * self.capacity / 100
                discharge_power = min(
                    self.max_discharge,
                    discharge_room,
                    net_load[i]
                )
                schedule[i] = -discharge_power
                soc -= (discharge_power / self.efficiency / self.capacity) * 100
            
            soc = np.clip(soc, self.soc_min, self.soc_max)
        
        return schedule
    
    def _calculate_soc(
        self, 
        initial_soc: float, 
        battery_power: np.ndarray
    ) -> np.ndarray:
        """Calculate SOC trajectory given battery power schedule"""
        soc = np.zeros(len(battery_power))
        soc[0] = initial_soc
        
        for i in range(1, len(battery_power)):
            if battery_power[i-1] > 0:  # Charging
                delta = battery_power[i-1] * self.efficiency / self.capacity * 100
            else:  # Discharging
                delta = battery_power[i-1] / self.efficiency / self.capacity * 100
            
            soc[i] = np.clip(soc[i-1] + delta, self.soc_min, self.soc_max)
        
        return soc
    
    def _calculate_grid_import(
        self,
        battery_power: np.ndarray,
        net_load: np.ndarray
    ) -> np.ndarray:
        """Calculate grid import after battery"""
        residual = net_load + battery_power  # battery_power positive = charging = more import
        return np.maximum(0, residual)
    
    def _calculate_grid_export(
        self,
        battery_power: np.ndarray,
        net_load: np.ndarray
    ) -> np.ndarray:
        """Calculate grid export after battery"""
        residual = net_load + battery_power
        return np.maximum(0, -residual)
    
    def _estimate_savings(
        self,
        battery_power: np.ndarray,
        net_load: np.ndarray,
        prices: np.ndarray
    ) -> float:
        """Estimate cost savings from optimization vs no battery"""
        # Cost without battery
        import_no_battery = np.maximum(0, net_load)
        cost_no_battery = np.sum(import_no_battery * prices)
        
        # Cost with battery
        grid_import = self._calculate_grid_import(battery_power, net_load)
        grid_export = self._calculate_grid_export(battery_power, net_load)
        cost_with_battery = np.sum(grid_import * prices) - np.sum(grid_export * prices * 0.8)
        
        return max(0, cost_no_battery - cost_with_battery)
    
    def _fallback_schedule(
        self,
        initial_soc: float,
        net_load: np.ndarray,
        prices: np.ndarray
    ) -> Dict:
        """Fallback to rule-based when optimization fails"""
        schedule = self._rule_based_schedule(initial_soc, net_load, prices)
        soc = self._calculate_soc(initial_soc, schedule)
        
        return {
            'success': True,
            'method': 'rule_based',
            'battery_schedule_kw': schedule.tolist(),
            'soc_trajectory': soc.tolist(),
            'estimated_savings': 0.0,
            'horizon_hours': len(schedule)
        }
    
    def get_recommendation(
        self,
        current_soc: float,
        current_load: float,
        current_solar: float,
        current_wind: float,
        current_price: float,
        next_hour_price: float
    ) -> Dict:
        """Get immediate action recommendation"""
        net_load = current_load - current_solar - current_wind
        
        # Simple decision logic
        if net_load < 0:  # Surplus
            if current_soc < 90:
                action = "charge"
                power = min(self.max_charge, abs(net_load))
                reason = "Storing excess renewable generation"
            else:
                action = "export"
                power = 0
                reason = "Battery full, exporting to grid"
                
        elif current_price > next_hour_price * 1.2:
            # Price is high and dropping
            if current_soc > 30:
                action = "discharge"
                power = min(self.max_discharge, net_load)
                reason = "Discharging at peak price"
            else:
                action = "import"
                power = 0
                reason = "Battery too low to discharge"
                
        elif current_price < next_hour_price * 0.8:
            # Price is low and rising
            if current_soc < 85:
                action = "charge"
                power = min(self.max_charge, self.capacity * 0.15)
                reason = "Charging at low price"
            else:
                action = "hold"
                power = 0
                reason = "Battery sufficiently charged"
        else:
            action = "hold"
            power = 0
            reason = "No advantageous action"
        
        return {
            'action': action,
            'power_kw': power,
            'reason': reason,
            'current_soc': current_soc,
            'net_load': net_load,
            'current_price': current_price
        }
