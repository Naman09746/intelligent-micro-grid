/**
 * Battery optimization display component
 */
import { Battery, DollarSign } from 'lucide-react';
import type { BatteryOptimization } from '../types';

interface BatteryOptimizationPanelProps {
    optimization?: BatteryOptimization;
    microgridName: string;
}

export function BatteryOptimizationPanel({ optimization, microgridName }: BatteryOptimizationPanelProps) {
    if (!optimization) {
        return (
            <div className="card card-battery">
                <div className="card-header">
                    <h3 className="card-title">
                        <Battery size={18} />
                        Battery Optimization - {microgridName}
                    </h3>
                </div>
                <div className="loading">
                    <div className="spinner" />
                </div>
            </div>
        );
    }

    const { current_recommendation, optimization: optResult } = optimization;

    const getActionColor = (action: string) => {
        switch (action) {
            case 'charge': return 'var(--accent-success)';
            case 'discharge': return 'var(--accent-warning)';
            case 'export': return 'var(--accent-info)';
            case 'import': return 'var(--accent-danger)';
            default: return 'var(--text-muted)';
        }
    };

    const getActionIcon = (action: string) => {
        switch (action) {
            case 'charge': return '⚡ Charging';
            case 'discharge': return '🔋 Discharging';
            case 'export': return '📤 Exporting';
            case 'import': return '📥 Importing';
            default: return '⏸️ Holding';
        }
    };

    return (
        <div className="card card-battery">
            <div className="card-header">
                <h3 className="card-title">
                    <Battery size={18} />
                    Battery Optimization - {microgridName}
                </h3>
                {optResult.success && (
                    <span style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '0.25rem',
                        fontSize: '0.75rem',
                        color: 'var(--accent-success)'
                    }}>
                        <DollarSign size={14} />
                        Saves ${optResult.estimated_savings.toFixed(2)}
                    </span>
                )}
            </div>

            {/* Current Recommendation */}
            <div style={{
                background: 'var(--glass-bg)',
                borderRadius: 'var(--radius-md)',
                padding: '1rem',
                marginBottom: '1rem',
                borderLeft: `4px solid ${getActionColor(current_recommendation.action)}`
            }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div>
                        <div style={{
                            fontSize: '1.125rem',
                            fontWeight: 600,
                            color: getActionColor(current_recommendation.action),
                            marginBottom: '0.25rem'
                        }}>
                            {getActionIcon(current_recommendation.action)}
                        </div>
                        <div style={{ fontSize: '0.875rem', color: 'var(--text-secondary)' }}>
                            {current_recommendation.reason}
                        </div>
                    </div>

                    {current_recommendation.power_kw > 0 && (
                        <div style={{ textAlign: 'right' }}>
                            <div style={{ fontSize: '1.5rem', fontWeight: 700 }}>
                                {current_recommendation.power_kw.toFixed(1)}
                            </div>
                            <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>kW</div>
                        </div>
                    )}
                </div>
            </div>

            {/* Current State */}
            <div className="metrics-grid">
                <div className="metric">
                    <span className="metric-label">Current SOC</span>
                    <span className="metric-value battery">
                        {current_recommendation.current_soc.toFixed(0)}%
                    </span>
                </div>
                <div className="metric">
                    <span className="metric-label">Net Load</span>
                    <span className={`metric-value ${current_recommendation.net_load > 0 ? 'danger' : 'success'}`}>
                        {current_recommendation.net_load.toFixed(1)} kW
                    </span>
                </div>
                <div className="metric">
                    <span className="metric-label">Current Price</span>
                    <span className="metric-value">
                        ${current_recommendation.current_price.toFixed(2)}/kWh
                    </span>
                </div>
                <div className="metric">
                    <span className="metric-label">Forecast Hours</span>
                    <span className="metric-value">
                        {optResult.horizon_hours}h
                    </span>
                </div>
            </div>

            {/* SOC Trajectory Preview */}
            {optResult.soc_trajectory.length > 0 && (
                <div style={{ marginTop: '1rem' }}>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginBottom: '0.5rem' }}>
                        SOC Forecast (next {optResult.horizon_hours}h)
                    </div>
                    <div style={{
                        display: 'flex',
                        height: '40px',
                        gap: '2px',
                        alignItems: 'flex-end'
                    }}>
                        {optResult.soc_trajectory.slice(0, 24).map((soc, i) => (
                            <div
                                key={i}
                                style={{
                                    flex: 1,
                                    height: `${soc}%`,
                                    background: soc > 80 ? 'var(--accent-success)' :
                                        soc > 50 ? 'var(--accent-primary)' :
                                            soc > 20 ? 'var(--accent-warning)' : 'var(--accent-danger)',
                                    borderRadius: '2px 2px 0 0',
                                    opacity: 0.7 + (i / 48)
                                }}
                                title={`Hour ${i + 1}: ${soc.toFixed(0)}%`}
                            />
                        ))}
                    </div>
                </div>
            )}
        </div>
    );
}

// Simple battery status for overview
interface BatteryStatusCardProps {
    microgridId: string;
    name: string;
    soc: number;
    powerKw: number;
    status: string;
}

export function BatteryStatusCard({ name, soc, powerKw, status }: BatteryStatusCardProps) {
    const getBatteryClass = () => {
        if (soc >= 80) return 'battery-high';
        if (soc >= 50) return 'battery-medium';
        if (soc >= 20) return 'battery-low';
        return 'battery-critical';
    };

    return (
        <div className="card" style={{ padding: '1rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
                <span style={{ fontWeight: 600 }}>{name}</span>
                <span style={{
                    fontSize: '0.75rem',
                    color: status === 'charging' ? 'var(--accent-success)' :
                        status === 'discharging' ? 'var(--accent-warning)' : 'var(--text-muted)'
                }}>
                    {status === 'charging' && '⚡'}
                    {status === 'discharging' && '🔋'}
                    {status.charAt(0).toUpperCase() + status.slice(1)}
                </span>
            </div>
            <div className="battery-gauge">
                <div className={`battery-fill ${getBatteryClass()}`} style={{ width: `${soc}%` }}>
                    <span className="battery-label">{soc.toFixed(0)}%</span>
                </div>
            </div>
            {powerKw !== 0 && (
                <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '0.25rem', textAlign: 'right' }}>
                    {Math.abs(powerKw).toFixed(1)} kW
                </div>
            )}
        </div>
    );
}
