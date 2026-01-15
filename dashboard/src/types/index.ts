/**
 * TypeScript type definitions for the Microgrid Energy System
 */

// Microgrid Types
export interface MicrogridConfig {
  name: string;
  location: string;
  solar_capacity_kw: number;
  wind_capacity_kw: number;
  battery_capacity_kwh: number;
  max_load_kw: number;
}

export interface MicrogridState {
  microgrid_id: string;
  name: string;
  location: string;
  timestamp: string;
  load_kw: number;
  solar_kw: number;
  wind_kw: number;
  battery_soc: number;
  battery_power_kw: number;
  grid_import_kw: number;
  grid_export_kw: number;
  energy_price: number;
  status: 'normal' | 'warning' | 'critical' | 'healthy';
  health_score: number;
  net_load?: number;
  renewable_fraction?: number;
  config?: MicrogridConfig;
}

export interface MicrogridSummary {
  microgrid_id: string;
  name: string;
  location: string;
  status: string;
  health_score: number;
}

// Forecast Types
export interface ForecastData {
  microgrid_id: string;
  created_at: string;
  horizon_hours: number;
  timestamps: string[];
  load_forecast: number[];
  solar_forecast: number[];
  wind_forecast: number[];
  price_forecast: number[];
  net_load_forecast?: number[];
  confidence?: number;
}

// Battery Types
export interface BatteryRecommendation {
  action: 'charge' | 'discharge' | 'hold' | 'export' | 'import';
  power_kw: number;
  reason: string;
  current_soc: number;
  net_load: number;
  current_price: number;
}

export interface OptimizationResult {
  success: boolean;
  method?: string;
  battery_schedule_kw: number[];
  soc_trajectory: number[];
  estimated_savings: number;
  horizon_hours: number;
  grid_import?: number[];
  grid_export?: number[];
}

export interface BatteryOptimization {
  microgrid_id: string;
  current_recommendation: BatteryRecommendation;
  optimization: OptimizationResult;
  timestamps: string[];
}

// Trading Types
export interface MicrogridBalance {
  microgrid_id: string;
  load_kw: number;
  generation_kw: number;
  battery_power_kw: number;
  net_load_kw: number;
  surplus_kw: number;
  deficit_kw: number;
  status: 'surplus' | 'deficit' | 'balanced';
}

export interface TradeOpportunity {
  seller_id: string;
  buyer_id: string;
  energy_kwh: number;
  suggested_price: number;
  buyer_savings: number;
  seller_revenue: number;
  total_benefit: number;
}

export interface TradeRecord {
  id: string;
  seller: string;
  buyer: string;
  energy: number;
  price: number;
  value: number;
  timestamp: string;
}

export interface TradingSummary {
  period_hours: number;
  total_trades: number;
  total_energy_kwh: number;
  total_value: number;
  total_fees: number;
  average_price: number;
  microgrid_stats?: Record<string, MicrogridTradingStats>;
  recent_trades: TradeRecord[];
}

export interface MicrogridTradingStats {
  energy_sold_kwh: number;
  energy_bought_kwh: number;
  revenue: number;
  spending: number;
  net_position: number;
  net_value: number;
}

export interface TradingData {
  timestamp: string;
  microgrid_balances: Record<string, MicrogridBalance>;
  opportunities: TradeOpportunity[];
  trading_summary: TradingSummary;
}

// Alert Types
export interface Alert {
  timestamp?: string;
  microgrid_id?: string;
  alert_type: 'fault' | 'anomaly' | 'warning' | 'info';
  severity: 'critical' | 'high' | 'medium' | 'low';
  message: string;
  source?: string;
  confidence?: number;
  acknowledged: boolean;
  resolved: boolean;
}

export interface AlertSummary {
  critical: number;
  high: number;
  medium: number;
  low: number;
  total: number;
}

// System Types
export interface SystemStatus {
  timestamp: string;
  status: 'healthy' | 'warning' | 'critical';
  overall_health: number;
  total_load_kw: number;
  total_solar_kw: number;
  total_wind_kw: number;
  total_generation_kw: number;
  average_battery_soc: number;
  self_sufficiency: number;
  active_microgrids: number;
  recent_trades: number;
  trading_volume_kwh: number;
}

// Energy Flow Types
export interface EnergyFlow {
  microgrid_id: string;
  name: string;
  solar_kw: number;
  wind_kw: number;
  load_kw: number;
  battery_power_kw: number;
  grid_import_kw: number;
  grid_export_kw: number;
  net_position: number;
}

export interface EnergyFlowData {
  timestamp: string;
  microgrids: EnergyFlow[];
  totals: {
    solar_kw: number;
    wind_kw: number;
    load_kw: number;
    net_position: number;
  };
}

// Chart data types
export interface ChartDataPoint {
  time: string;
  hour: number;
  load?: number;
  solar?: number;
  wind?: number;
  price?: number;
  soc?: number;
}
