/**
 * Microgrid status card component
 */
import { Sun, Wind, Battery, Zap, MapPin } from 'lucide-react';
import type { MicrogridState } from '../types';

interface MicrogridCardProps {
    microgrid: MicrogridState;
    onClick?: () => void;
}

export function MicrogridCard({ microgrid, onClick }: MicrogridCardProps) {
    const status = microgrid.status === 'normal' ? 'healthy' : microgrid.status;
    const soc = microgrid.battery_soc;

    const getBatteryClass = () => {
        if (soc >= 80) return 'battery-high';
        if (soc >= 50) return 'battery-medium';
        if (soc >= 20) return 'battery-low';
        return 'battery-critical';
    };

    const netLoad = microgrid.load_kw - microgrid.solar_kw - microgrid.wind_kw;
    const renewableFraction = microgrid.load_kw > 0
        ? ((microgrid.solar_kw + microgrid.wind_kw) / microgrid.load_kw * 100)
        : 100;

    return (
        <div className={`card microgrid-card ${status}`} onClick={onClick} style={{ cursor: onClick ? 'pointer' : 'default' }}>
            <div className="microgrid-header">
                <div>
                    <h3 className="microgrid-name">{microgrid.name}</h3>
                    <div className="microgrid-location">
                        <MapPin size={12} style={{ marginRight: '0.25rem', verticalAlign: 'middle' }} />
                        {microgrid.location}
                    </div>
                </div>
                <span className={`health-badge ${status}`}>
                    {microgrid.health_score.toFixed(0)}% Health
                </span>
            </div>

            <div className="metrics-grid">
                {/* Solar */}
                <div className="metric">
                    <span className="metric-label">Solar</span>
                    <span className="metric-value solar">
                        <Sun size={16} />
                        {microgrid.solar_kw.toFixed(1)}
                        <span className="metric-unit">kW</span>
                    </span>
                </div>

                {/* Wind */}
                <div className="metric">
                    <span className="metric-label">Wind</span>
                    <span className="metric-value wind">
                        <Wind size={16} />
                        {microgrid.wind_kw.toFixed(1)}
                        <span className="metric-unit">kW</span>
                    </span>
                </div>

                {/* Load */}
                <div className="metric">
                    <span className="metric-label">Load</span>
                    <span className="metric-value load">
                        <Zap size={16} />
                        {microgrid.load_kw.toFixed(1)}
                        <span className="metric-unit">kW</span>
                    </span>
                </div>

                {/* Net Position */}
                <div className="metric">
                    <span className="metric-label">Net</span>
                    <span className={`metric-value ${netLoad > 0 ? 'danger' : 'success'}`}>
                        {netLoad > 0 ? '+' : ''}{netLoad.toFixed(1)}
                        <span className="metric-unit">kW</span>
                    </span>
                </div>
            </div>

            {/* Battery Gauge */}
            <div style={{ marginTop: '1rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.25rem' }}>
                    <span className="metric-label">
                        <Battery size={12} style={{ marginRight: '0.25rem', verticalAlign: 'middle' }} />
                        Battery
                    </span>
                    <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                        {microgrid.battery_power_kw > 0 ? 'Charging' : microgrid.battery_power_kw < 0 ? 'Discharging' : 'Idle'}
                    </span>
                </div>
                <div className="battery-gauge">
                    <div className={`battery-fill ${getBatteryClass()}`} style={{ width: `${soc}%` }}>
                        <span className="battery-label">{soc.toFixed(0)}%</span>
                    </div>
                </div>
            </div>

            {/* Renewable Fraction */}
            <div style={{
                marginTop: '1rem',
                padding: '0.5rem',
                background: 'var(--glass-bg)',
                borderRadius: 'var(--radius-sm)',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center'
            }}>
                <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                    Renewable Coverage
                </span>
                <span style={{
                    fontSize: '0.875rem',
                    fontWeight: 600,
                    color: renewableFraction >= 100 ? 'var(--accent-success)' : 'var(--text-primary)'
                }}>
                    {Math.min(renewableFraction, 100).toFixed(0)}%
                </span>
            </div>
        </div>
    );
}
