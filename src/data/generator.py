"""
Synthetic data generator for microgrid energy system
Generates realistic microgrid data patterns including:
- Load profiles (residential, commercial, industrial patterns)
- Solar generation (with weather and time-of-day effects)
- Wind generation (with weather variability)
- Battery state of charge
- Energy pricing (time-of-use and dynamic)
- Fault events and anomalies
"""
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import logging
from pathlib import Path

from src.config import MICROGRIDS, DATA_DIR, BATTERY_SOC_MIN, BATTERY_SOC_MAX

logger = logging.getLogger(__name__)


class DataGenerator:
    """Generate synthetic microgrid data with realistic patterns"""
    
    def __init__(self, seed: int = 42):
        np.random.seed(seed)
        self.microgrids = MICROGRIDS
        self.data_cache: Dict[str, pd.DataFrame] = {}
    
    async def ensure_data_exists(self) -> None:
        """Generate data if it doesn't exist"""
        for mg_id in self.microgrids.keys():
            await self.generate_microgrid_data(mg_id)
    
    async def generate_microgrid_data(
        self, 
        microgrid_id: str,
        start_date: datetime = None,
        periods: int = 8760,  # 1 year of hourly data
        freq: str = 'H'
    ) -> pd.DataFrame:
        """Generate complete dataset for a microgrid"""
        
        if start_date is None:
            start_date = datetime(2024, 1, 1)
        
        # Create time index
        timestamps = pd.date_range(start=start_date, periods=periods, freq=freq)
        
        # Get microgrid configuration
        config = self.microgrids.get(microgrid_id, self.microgrids["microgrid_A"])
        
        # Generate each component
        df = pd.DataFrame({"timestamp": timestamps})
        df["microgrid_id"] = microgrid_id
        
        # Weather data
        df = self._add_weather_data(df)
        
        # Load profile
        df = self._add_load_profile(df, config)
        
        # Solar generation
        df = self._add_solar_generation(df, config)
        
        # Wind generation
        df = self._add_wind_generation(df, config)
        
        # Energy pricing
        df = self._add_energy_pricing(df)
        
        # Battery simulation
        df = self._simulate_battery(df, config)
        
        # Add faults and anomalies
        df = self._add_faults(df)
        
        # Cache the data
        self.data_cache[microgrid_id] = df
        
        # Save to CSV
        output_path = DATA_DIR / f"{microgrid_id}_data.csv"
        df.to_csv(output_path, index=False)
        logger.info(f"Generated {len(df)} records for {microgrid_id}")
        
        return df
    
    def _add_weather_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add synthetic weather data"""
        n = len(df)
        
        # Temperature: seasonal + daily variation + noise
        day_of_year = df["timestamp"].dt.dayofyear
        hour = df["timestamp"].dt.hour
        
        # Seasonal temperature (peaks in summer)
        seasonal_temp = 15 + 15 * np.sin(2 * np.pi * (day_of_year - 80) / 365)
        
        # Daily variation
        daily_temp = 5 * np.sin(2 * np.pi * (hour - 6) / 24)
        
        df["temperature_c"] = seasonal_temp + daily_temp + np.random.normal(0, 2, n)
        
        # Cloud cover: varies throughout day and by season
        base_clouds = 30 + 20 * np.sin(2 * np.pi * (day_of_year - 170) / 365)
        df["cloud_cover_percent"] = np.clip(
            base_clouds + np.random.normal(0, 15, n),
            0, 100
        )
        
        # Wind speed: log-normal distribution with seasonal variation
        base_wind = 4 + 2 * np.cos(2 * np.pi * day_of_year / 365)
        df["wind_speed_ms"] = np.clip(
            np.random.lognormal(np.log(base_wind), 0.5, n),
            0, 25
        )
        
        return df
    
    def _add_load_profile(self, df: pd.DataFrame, config: dict) -> pd.DataFrame:
        """Generate realistic load profile"""
        n = len(df)
        hour = df["timestamp"].dt.hour
        day_of_week = df["timestamp"].dt.dayofweek
        month = df["timestamp"].dt.month
        
        max_load = config["max_load_kw"]
        
        # Base load (20-30% of max)
        base_load = max_load * 0.25
        
        # Time-of-day pattern
        hourly_pattern = np.array([
            0.4, 0.35, 0.32, 0.30, 0.32, 0.40,  # 00-05: Night
            0.55, 0.70, 0.80, 0.85, 0.82, 0.78,  # 06-11: Morning
            0.75, 0.72, 0.70, 0.72, 0.78, 0.90,  # 12-17: Afternoon
            0.95, 1.00, 0.90, 0.75, 0.60, 0.50   # 18-23: Evening
        ])
        
        load_multiplier = hourly_pattern[hour]
        
        # Weekend reduction (0.7x on weekends)
        weekend_factor = np.where(day_of_week >= 5, 0.7, 1.0)
        
        # Seasonal variation (higher in summer/winter for HVAC)
        seasonal_factor = 1 + 0.2 * np.cos(2 * np.pi * (month - 1) / 12)
        
        # Calculate load
        df["load_kw"] = (
            base_load + 
            (max_load - base_load) * load_multiplier * weekend_factor * seasonal_factor +
            np.random.normal(0, max_load * 0.05, n)
        )
        
        df["load_kw"] = np.clip(df["load_kw"], base_load * 0.5, max_load * 1.2)
        
        return df
    
    def _add_solar_generation(self, df: pd.DataFrame, config: dict) -> pd.DataFrame:
        """Generate solar power output"""
        n = len(df)
        hour = df["timestamp"].dt.hour
        day_of_year = df["timestamp"].dt.dayofyear
        
        solar_capacity = config["solar_capacity_kw"]
        
        # Solar irradiance model
        # Sunrise/sunset times vary by day of year
        sunrise = 6 - 1.5 * np.cos(2 * np.pi * (day_of_year - 172) / 365)
        sunset = 18 + 1.5 * np.cos(2 * np.pi * (day_of_year - 172) / 365)
        
        # Solar angle factor
        sun_angle = np.maximum(0, np.sin(
            np.pi * (hour - sunrise) / (sunset - sunrise)
        ))
        
        # Apply only during daylight
        sun_angle = np.where((hour >= sunrise) & (hour <= sunset), sun_angle, 0)
        
        # Cloud cover reduction
        cloud_factor = 1 - 0.7 * (df["cloud_cover_percent"] / 100)
        
        # Temperature derating (efficiency drops above 25°C)
        temp_factor = np.where(
            df["temperature_c"] > 25,
            1 - 0.004 * (df["temperature_c"] - 25),
            1.0
        )
        
        # Calculate solar output
        df["solar_kw"] = (
            solar_capacity * sun_angle * cloud_factor * temp_factor +
            np.random.normal(0, solar_capacity * 0.02, n)
        )
        
        df["solar_kw"] = np.clip(df["solar_kw"], 0, solar_capacity)
        
        return df
    
    def _add_wind_generation(self, df: pd.DataFrame, config: dict) -> pd.DataFrame:
        """Generate wind power output using power curve"""
        wind_capacity = config["wind_capacity_kw"]
        wind_speed = df["wind_speed_ms"]
        
        # Cut-in: 3 m/s, Rated: 12 m/s, Cut-out: 25 m/s
        cut_in, rated, cut_out = 3, 12, 25
        
        # Power curve approximation
        power = np.where(
            wind_speed < cut_in, 0,
            np.where(
                wind_speed < rated,
                wind_capacity * ((wind_speed - cut_in) / (rated - cut_in)) ** 3,
                np.where(
                    wind_speed < cut_out,
                    wind_capacity,
                    0  # Cut-out protection
                )
            )
        )
        
        # Add some noise
        df["wind_kw"] = np.clip(
            power + np.random.normal(0, wind_capacity * 0.03, len(df)),
            0, wind_capacity
        )
        
        return df
    
    def _add_energy_pricing(self, df: pd.DataFrame) -> pd.DataFrame:
        """Generate dynamic energy pricing"""
        n = len(df)
        hour = df["timestamp"].dt.hour
        day_of_week = df["timestamp"].dt.dayofweek
        month = df["timestamp"].dt.month
        
        # Base price ($/kWh)
        base_price = 5.0
        
        # Time-of-use pricing
        tou_pattern = np.array([
            0.6, 0.5, 0.5, 0.5, 0.5, 0.6,   # 00-05: Off-peak
            0.8, 1.0, 1.2, 1.1, 1.0, 0.9,   # 06-11: Morning ramp
            0.85, 0.8, 0.85, 0.9, 1.1, 1.4,  # 12-17: Afternoon
            1.6, 1.5, 1.3, 1.1, 0.9, 0.7    # 18-23: Evening peak
        ])
        
        price_multiplier = tou_pattern[hour]
        
        # Weekend discounts
        weekend_factor = np.where(day_of_week >= 5, 0.85, 1.0)
        
        # Seasonal variation
        seasonal = 1 + 0.15 * np.abs(np.cos(np.pi * (month - 7) / 6))
        
        # Random market fluctuations
        market_noise = np.random.normal(0, 0.5, n)
        
        df["energy_price"] = np.clip(
            base_price * price_multiplier * weekend_factor * seasonal + market_noise,
            2.0, 15.0
        )
        
        return df
    
    def _simulate_battery(self, df: pd.DataFrame, config: dict) -> pd.DataFrame:
        """Simulate battery state of charge based on energy balance"""
        battery_capacity = config["battery_capacity_kwh"]
        
        # Net energy balance (generation - load)
        net_energy = df["solar_kw"] + df["wind_kw"] - df["load_kw"]
        
        # Initialize SOC
        soc = np.zeros(len(df))
        soc[0] = 50.0  # Start at 50%
        
        battery_power = np.zeros(len(df))
        grid_import = np.zeros(len(df))
        grid_export = np.zeros(len(df))
        
        for i in range(1, len(df)):
            # Previous SOC
            prev_soc = soc[i-1]
            
            # Energy delta in kWh (assuming 1-hour intervals)
            energy_delta = net_energy.iloc[i]
            
            if energy_delta > 0:
                # Surplus: charge battery or export
                charge_capacity = (BATTERY_SOC_MAX - prev_soc) * battery_capacity / 100
                charge_amount = min(energy_delta, charge_capacity, battery_capacity * 0.2)
                
                battery_power[i] = charge_amount
                grid_export[i] = max(0, energy_delta - charge_amount)
                
                soc[i] = prev_soc + (charge_amount / battery_capacity) * 100
                
            else:
                # Deficit: discharge battery or import
                discharge_capacity = (prev_soc - BATTERY_SOC_MIN) * battery_capacity / 100
                discharge_amount = min(abs(energy_delta), discharge_capacity, battery_capacity * 0.25)
                
                battery_power[i] = -discharge_amount
                grid_import[i] = max(0, abs(energy_delta) - discharge_amount)
                
                soc[i] = prev_soc - (discharge_amount / battery_capacity) * 100
            
            soc[i] = np.clip(soc[i], BATTERY_SOC_MIN, BATTERY_SOC_MAX)
        
        df["battery_soc_percent"] = soc
        df["battery_power_kw"] = battery_power
        df["grid_import_kw"] = grid_import
        df["grid_export_kw"] = grid_export
        
        return df
    
    def _add_faults(self, df: pd.DataFrame, fault_probability: float = 0.002) -> pd.DataFrame:
        """Add random fault events"""
        n = len(df)
        
        # Fault types and their probabilities
        fault_types = ["none", "battery_fault", "solar_failure", "sensor_anomaly", "load_spike"]
        weights = [0.995, 0.001, 0.001, 0.002, 0.001]
        
        df["fault"] = np.random.choice(fault_types, n, p=weights)
        
        # Apply fault effects
        fault_mask = df["fault"] == "solar_failure"
        df.loc[fault_mask, "solar_kw"] = 0
        
        spike_mask = df["fault"] == "load_spike"
        df.loc[spike_mask, "load_kw"] *= 1.5
        
        return df
    
    def get_latest_data(
        self, 
        microgrid_id: str, 
        hours: int = 24
    ) -> pd.DataFrame:
        """Get most recent data for a microgrid"""
        if microgrid_id in self.data_cache:
            return self.data_cache[microgrid_id].tail(hours)
        
        # Try loading from file
        filepath = DATA_DIR / f"{microgrid_id}_data.csv"
        if filepath.exists():
            df = pd.read_csv(filepath, parse_dates=["timestamp"])
            self.data_cache[microgrid_id] = df
            return df.tail(hours)
        
        return pd.DataFrame()
    
    def get_training_data(
        self, 
        microgrid_id: str,
        target_col: str = "load_kw"
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Get data formatted for ML training"""
        if microgrid_id not in self.data_cache:
            filepath = DATA_DIR / f"{microgrid_id}_data.csv"
            if filepath.exists():
                self.data_cache[microgrid_id] = pd.read_csv(
                    filepath, parse_dates=["timestamp"]
                )
        
        df = self.data_cache.get(microgrid_id)
        if df is None:
            return np.array([]), np.array([])
        
        # Feature engineering
        features = df[[
            "load_kw", "solar_kw", "wind_kw", 
            "temperature_c", "cloud_cover_percent", "wind_speed_ms",
            "energy_price", "battery_soc_percent"
        ]].values
        
        targets = df[target_col].values
        
        return features, targets
