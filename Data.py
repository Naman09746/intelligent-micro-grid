import numpy as np
import pandas as pd

# -----------------------------
# CONFIGURATION
# -----------------------------
START_DATE = "2025-01-01"
DAYS = 120                      # ~4 months
FREQ = "H"                      # Hourly data
MICROGRIDS = ["A", "B", "C"]

np.random.seed(42)

# Microgrid capacities (different for realism)
GRID_CONFIG = {
    "A": {"base_load": 12, "solar_cap": 25, "wind_cap": 10, "battery_kwh": 80},
    "B": {"base_load": 18, "solar_cap": 18, "wind_cap": 15, "battery_kwh": 120},
    "C": {"base_load": 10, "solar_cap": 30, "wind_cap": 8,  "battery_kwh": 60},
}

# -----------------------------
# HELPER FUNCTIONS
# -----------------------------

def daily_load_pattern(hour):
    """Human activity pattern"""
    if 6 <= hour <= 9:
        return 1.3
    elif 18 <= hour <= 22:
        return 1.5
    elif 0 <= hour <= 5:
        return 0.7
    return 1.0


def generate_solar(hour, capacity, cloud_factor):
    """Solar generation curve"""
    if hour < 6 or hour > 18:
        return 0.0
    sun_intensity = np.sin((hour - 6) / 12 * np.pi)
    return max(capacity * sun_intensity * cloud_factor, 0)


def generate_wind(capacity, prev_value):
    """Smooth stochastic wind"""
    change = np.random.normal(0, capacity * 0.05)
    value = prev_value + change
    return np.clip(value, 0, capacity)


def energy_price(hour):
    """Time-of-use pricing"""
    if 18 <= hour <= 22:
        return np.random.uniform(7, 9)   # peak
    elif 0 <= hour <= 5:
        return np.random.uniform(3, 4)   # off-peak
    return np.random.uniform(4.5, 6)


# -----------------------------
# MAIN DATA GENERATION
# -----------------------------

def generate_microgrid_data(grid_id):
    cfg = GRID_CONFIG[grid_id]

    time_index = pd.date_range(
        start=START_DATE,
        periods=DAYS * 24,
        freq=FREQ
    )

    battery_soc = 0.6  # start at 60%
    wind_prev = cfg["wind_cap"] * 0.5

    data = []

    for t in time_index:
        hour = t.hour

        # ---- Load Demand ----
        load = (
            cfg["base_load"]
            * daily_load_pattern(hour)
            * np.random.normal(1.0, 0.08)
        )

        # ---- Weather ----
        cloud_factor = np.clip(np.random.normal(0.85, 0.15), 0.4, 1.0)

        # ---- Generation ----
        solar = generate_solar(hour, cfg["solar_cap"], cloud_factor)
        wind = generate_wind(cfg["wind_cap"], wind_prev)
        wind_prev = wind

        generation = solar + wind

        # ---- Battery Logic ----
        net_energy = generation - load

        if net_energy > 0:  # charge
            battery_soc += net_energy / cfg["battery_kwh"]
        else:               # discharge
            battery_soc += net_energy / cfg["battery_kwh"]

        battery_soc = np.clip(battery_soc, 0.2, 1.0)

        # ---- Fault Injection ----
        fault_type = "none"

        # Solar failure
        if np.random.rand() < 0.005:
            solar = 0
            fault_type = "solar_failure"

        # Sudden demand spike
        if np.random.rand() < 0.003:
            load *= 1.8
            fault_type = "load_spike"

        # Battery degradation event
        if np.random.rand() < 0.002:
            battery_soc -= 0.15
            fault_type = "battery_fault"

        # Sensor noise anomaly
        if np.random.rand() < 0.004:
            load *= np.random.uniform(0.7, 1.3)
            fault_type = "sensor_anomaly"

        battery_soc = np.clip(battery_soc, 0.2, 1.0)

        # ---- Price ----
        price = energy_price(hour)

        data.append([
            t, load, solar, wind,
            battery_soc * 100,
            price, fault_type
        ])

    df = pd.DataFrame(
        data,
        columns=[
            "timestamp", "load_kw", "solar_kw",
            "wind_kw", "battery_soc_percent",
            "energy_price", "fault"
        ]
    )

    return df


# -----------------------------
# SAVE DATASETS
# -----------------------------

for grid in MICROGRIDS:
    df = generate_microgrid_data(grid)
    df.to_csv(f"microgrid_{grid}.csv", index=False)

print("✅ Microgrid datasets generated successfully.")
