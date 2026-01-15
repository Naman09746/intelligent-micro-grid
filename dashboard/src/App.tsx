/**
 * Microgrid Energy Coordination Dashboard
 * Main Application Component
 */
import { useState, useEffect, useCallback } from 'react';
import './index.css';

import {
  Header,
  MicrogridCard,
  ForecastChart,
  TradingPanel,
  BatteryOptimizationPanel,
  AlertsPanel,
  SystemOverview,
  EnergyFlowDiagram,
} from './components';

import api from './services/api';
import type {
  SystemStatus,
  MicrogridState,
  ForecastData,
  TradingData,
  BatteryOptimization,
  Alert,
  AlertSummary,
  EnergyFlowData,
} from './types';

// Mock data for development when API is not available
const mockSystemStatus: SystemStatus = {
  timestamp: new Date().toISOString(),
  status: 'healthy',
  overall_health: 94.5,
  total_load_kw: 42.5,
  total_solar_kw: 28.3,
  total_wind_kw: 18.7,
  total_generation_kw: 47.0,
  average_battery_soc: 65.2,
  self_sufficiency: 110.6,
  active_microgrids: 3,
  recent_trades: 12,
  trading_volume_kwh: 156.8
};

const mockMicrogrids: MicrogridState[] = [
  {
    microgrid_id: 'microgrid_A',
    name: 'Microgrid Alpha',
    location: 'Industrial Zone',
    timestamp: new Date().toISOString(),
    load_kw: 18.5,
    solar_kw: 12.3,
    wind_kw: 6.2,
    battery_soc: 72,
    battery_power_kw: 2.5,
    grid_import_kw: 0,
    grid_export_kw: 0,
    energy_price: 5.2,
    status: 'healthy',
    health_score: 96
  },
  {
    microgrid_id: 'microgrid_B',
    name: 'Microgrid Beta',
    location: 'Commercial District',
    timestamp: new Date().toISOString(),
    load_kw: 15.2,
    solar_kw: 10.1,
    wind_kw: 8.4,
    battery_soc: 58,
    battery_power_kw: -1.2,
    grid_import_kw: 0,
    grid_export_kw: 3.3,
    energy_price: 6.1,
    status: 'normal',
    health_score: 92
  },
  {
    microgrid_id: 'microgrid_C',
    name: 'Microgrid Gamma',
    location: 'Residential Area',
    timestamp: new Date().toISOString(),
    load_kw: 8.8,
    solar_kw: 5.9,
    wind_kw: 4.1,
    battery_soc: 65,
    battery_power_kw: 0,
    grid_import_kw: 0,
    grid_export_kw: 1.2,
    energy_price: 4.8,
    status: 'healthy',
    health_score: 95
  }
];

const generateMockForecast = (mgId: string): ForecastData => {
  const now = new Date();
  const timestamps = Array.from({ length: 24 }, (_, i) => {
    const t = new Date(now);
    t.setHours(now.getHours() + i);
    return t.toISOString();
  });

  return {
    microgrid_id: mgId,
    created_at: now.toISOString(),
    horizon_hours: 24,
    timestamps,
    load_forecast: timestamps.map((_, i) => 12 + 8 * Math.sin((i + 6) * Math.PI / 12) + Math.random() * 2),
    solar_forecast: timestamps.map((_, i) => {
      const hour = (now.getHours() + i) % 24;
      if (hour < 6 || hour > 19) return 0;
      return 15 * Math.sin((hour - 6) * Math.PI / 13) * (0.8 + Math.random() * 0.4);
    }),
    wind_forecast: timestamps.map(() => 4 + Math.random() * 8),
    price_forecast: timestamps.map((_, i) => {
      const hour = (now.getHours() + i) % 24;
      if (hour >= 17 && hour <= 21) return 7 + Math.random() * 2;
      if (hour >= 7 && hour <= 9) return 5.5 + Math.random() * 1;
      return 3.5 + Math.random() * 1.5;
    }),
    net_load_forecast: []
  };
};

function App() {
  const [systemStatus, setSystemStatus] = useState<SystemStatus | undefined>(mockSystemStatus);
  const [microgrids, setMicrogrids] = useState<MicrogridState[]>(mockMicrogrids);
  const [selectedMicrogrid, setSelectedMicrogrid] = useState<string>('microgrid_A');
  const [forecast, setForecast] = useState<ForecastData | undefined>(generateMockForecast('microgrid_A'));
  const [tradingData, setTradingData] = useState<TradingData | undefined>();
  const [batteryOpt, setBatteryOpt] = useState<BatteryOptimization | undefined>();
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [alertSummary, setAlertSummary] = useState<AlertSummary | undefined>({ critical: 0, high: 1, medium: 2, low: 5, total: 8 });
  const [energyFlow, setEnergyFlow] = useState<EnergyFlowData | undefined>();
  const [, setLoading] = useState(false);
  const [apiAvailable, setApiAvailable] = useState(false);

  // Check if API is available
  useEffect(() => {
    const checkApi = async () => {
      try {
        await api.getSystemStatus();
        setApiAvailable(true);
      } catch {
        console.log('API not available, using mock data');
        setApiAvailable(false);
        // Set mock energy flow
        setEnergyFlow({
          timestamp: new Date().toISOString(),
          microgrids: mockMicrogrids.map(mg => ({
            microgrid_id: mg.microgrid_id,
            name: mg.name,
            solar_kw: mg.solar_kw,
            wind_kw: mg.wind_kw,
            load_kw: mg.load_kw,
            battery_power_kw: mg.battery_power_kw,
            grid_import_kw: mg.grid_import_kw,
            grid_export_kw: mg.grid_export_kw,
            net_position: mg.solar_kw + mg.wind_kw - mg.load_kw
          })),
          totals: {
            solar_kw: mockMicrogrids.reduce((acc, mg) => acc + mg.solar_kw, 0),
            wind_kw: mockMicrogrids.reduce((acc, mg) => acc + mg.wind_kw, 0),
            load_kw: mockMicrogrids.reduce((acc, mg) => acc + mg.load_kw, 0),
            net_position: mockMicrogrids.reduce((acc, mg) => acc + mg.solar_kw + mg.wind_kw - mg.load_kw, 0)
          }
        });
        // Set mock trading data
        setTradingData({
          timestamp: new Date().toISOString(),
          microgrid_balances: {},
          opportunities: [
            { seller_id: 'microgrid_B', buyer_id: 'microgrid_A', energy_kwh: 3.2, suggested_price: 5.5, buyer_savings: 1.6, seller_revenue: 17.6, total_benefit: 3.4 },
            { seller_id: 'microgrid_C', buyer_id: 'microgrid_A', energy_kwh: 1.2, suggested_price: 5.0, buyer_savings: 0.8, seller_revenue: 6.0, total_benefit: 1.4 }
          ],
          trading_summary: { period_hours: 24, total_trades: 12, total_energy_kwh: 156.8, total_value: 862.4, total_fees: 8.62, average_price: 5.5, recent_trades: [] }
        });
        // Set mock battery optimization
        setBatteryOpt({
          microgrid_id: selectedMicrogrid,
          current_recommendation: {
            action: 'charge',
            power_kw: 5.2,
            reason: 'Low price period - storing excess solar',
            current_soc: 72,
            net_load: -5.2,
            current_price: 4.2
          },
          optimization: {
            success: true,
            battery_schedule_kw: Array.from({ length: 24 }, () => Math.random() * 10 - 3),
            soc_trajectory: Array.from({ length: 24 }, (_, i) => 50 + i * 2 + Math.random() * 5),
            estimated_savings: 24.50,
            horizon_hours: 24
          },
          timestamps: []
        });
      }
    };
    checkApi();
  }, []);

  // Fetch data from API
  const fetchData = useCallback(async () => {
    if (!apiAvailable) return;

    setLoading(true);
    try {
      const [status, flow, trading, alertData, alertSum] = await Promise.all([
        api.getSystemStatus(),
        api.getEnergyFlow(),
        api.getTradingOpportunities(),
        api.getAlerts(20),
        api.getAlertSummary()
      ]);

      setSystemStatus(status);
      setEnergyFlow(flow);
      setTradingData(trading);
      setAlerts(alertData.alerts);
      setAlertSummary(alertSum);

      // Fetch microgrid details
      const mgPromises = ['microgrid_A', 'microgrid_B', 'microgrid_C'].map(id => api.getMicrogrid(id));
      const mgData = await Promise.all(mgPromises);
      setMicrogrids(mgData);

    } catch (error) {
      console.error('Error fetching data:', error);
    } finally {
      setLoading(false);
    }
  }, [apiAvailable]);

  // Fetch forecast when selected microgrid changes
  useEffect(() => {
    const fetchForecast = async () => {
      if (!apiAvailable) {
        setForecast(generateMockForecast(selectedMicrogrid));
        return;
      }
      try {
        const [fc, battery] = await Promise.all([
          api.getForecast(selectedMicrogrid, 24),
          api.getBatteryOptimization(selectedMicrogrid)
        ]);
        setForecast(fc);
        setBatteryOpt(battery);
      } catch (error) {
        console.error('Error fetching forecast:', error);
        setForecast(generateMockForecast(selectedMicrogrid));
      }
    };
    fetchForecast();
  }, [selectedMicrogrid, apiAvailable]);

  // Auto-refresh every 30 seconds if API available
  useEffect(() => {
    if (apiAvailable) {
      fetchData();
      const interval = setInterval(fetchData, 30000);
      return () => clearInterval(interval);
    }
  }, [apiAvailable, fetchData]);

  const handleRefresh = () => {
    if (apiAvailable) {
      fetchData();
    } else {
      // Simulate refresh with mock data updates
      setMicrogrids(prev => prev.map(mg => ({
        ...mg,
        load_kw: mg.load_kw * (0.95 + Math.random() * 0.1),
        solar_kw: mg.solar_kw * (0.9 + Math.random() * 0.2),
        wind_kw: mg.wind_kw * (0.85 + Math.random() * 0.3),
        battery_soc: Math.min(100, Math.max(20, mg.battery_soc + (Math.random() - 0.5) * 5))
      })));
      setForecast(generateMockForecast(selectedMicrogrid));
    }
  };

  const handleExecuteTrades = async () => {
    if (apiAvailable) {
      try {
        await api.executeTrades();
        fetchData();
      } catch (error) {
        console.error('Error executing trades:', error);
      }
    } else {
      alert('Trading executed! (Demo mode)');
    }
  };

  const selectedMg = microgrids.find(m => m.microgrid_id === selectedMicrogrid);

  return (
    <div className="app-container">
      <Header
        systemStatus={systemStatus}
        alertSummary={alertSummary}
        onRefresh={handleRefresh}
      />

      <main className="main-content">
        {/* API Status Banner */}
        {!apiAvailable && (
          <div style={{
            background: 'rgba(245, 158, 11, 0.1)',
            border: '1px solid rgba(245, 158, 11, 0.3)',
            borderRadius: 'var(--radius-md)',
            padding: '0.75rem 1rem',
            marginBottom: '1rem',
            display: 'flex',
            alignItems: 'center',
            gap: '0.5rem',
            fontSize: '0.875rem',
            color: 'var(--accent-warning)'
          }}>
            <span>⚠️</span>
            <span>Demo Mode - Backend API not connected. Showing simulated data.</span>
            <span style={{ marginLeft: 'auto', fontSize: '0.75rem', color: 'var(--text-muted)' }}>
              Start the backend with: <code style={{ background: 'var(--bg-tertiary)', padding: '0.125rem 0.5rem', borderRadius: '4px' }}>uvicorn src.main:app --reload</code>
            </span>
          </div>
        )}

        {/* System Overview Cards */}
        <section style={{ marginBottom: 'var(--spacing-xl)' }}>
          <SystemOverview status={systemStatus} />
        </section>

        {/* Main Grid */}
        <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: 'var(--spacing-lg)' }}>

          {/* Left Column */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--spacing-lg)' }}>

            {/* Microgrid Cards */}
            <section>
              <div className="section-header">
                <h2 className="section-title">Microgrids</h2>
              </div>
              <div className="grid grid-cols-3">
                {microgrids.map((mg) => (
                  <MicrogridCard
                    key={mg.microgrid_id}
                    microgrid={mg}
                    onClick={() => setSelectedMicrogrid(mg.microgrid_id)}
                  />
                ))}
              </div>
            </section>

            {/* Energy Flow */}
            <section>
              <EnergyFlowDiagram data={energyFlow} />
            </section>

            {/* Forecast Chart */}
            <section>
              <div className="card">
                <div className="card-header">
                  <h3 className="card-title">
                    24-Hour Forecast: {selectedMg?.name || 'Select Microgrid'}
                  </h3>
                  <div className="tabs" style={{ marginBottom: 0 }}>
                    {microgrids.map((mg) => (
                      <button
                        key={mg.microgrid_id}
                        className={`tab ${selectedMicrogrid === mg.microgrid_id ? 'active' : ''}`}
                        onClick={() => setSelectedMicrogrid(mg.microgrid_id)}
                      >
                        {mg.name.split(' ')[1]}
                      </button>
                    ))}
                  </div>
                </div>
                {forecast && <ForecastChart forecast={forecast} />}
              </div>
            </section>
          </div>

          {/* Right Column */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--spacing-lg)' }}>

            {/* Battery Optimization */}
            <BatteryOptimizationPanel
              optimization={batteryOpt}
              microgridName={selectedMg?.name || 'Alpha'}
            />

            {/* Trading */}
            <TradingPanel
              tradingData={tradingData}
              onExecuteTrades={handleExecuteTrades}
            />

            {/* Alerts */}
            <AlertsPanel alerts={alerts} summary={alertSummary} />
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer style={{
        padding: 'var(--spacing-md) var(--spacing-lg)',
        borderTop: '1px solid var(--glass-border)',
        textAlign: 'center',
        fontSize: '0.75rem',
        color: 'var(--text-muted)'
      }}>
        <p>MicroGrid AI - Intelligent Energy Coordination System</p>
        <p style={{ marginTop: '0.25rem' }}>
          {apiAvailable ? '🟢 Connected to Backend' : '🟡 Demo Mode'} |
          Last updated: {new Date().toLocaleTimeString()}
        </p>
      </footer>
    </div>
  );
}

export default App;
