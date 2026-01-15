/**
 * Energy flow visualization diagram
 */
import { Sun, Wind, Zap, Building2 } from 'lucide-react';
import type { EnergyFlowData } from '../types';

interface EnergyFlowDiagramProps {
    data?: EnergyFlowData;
}

export function EnergyFlowDiagram({ data }: EnergyFlowDiagramProps) {
    if (!data) {
        return (
            <div className="card">
                <div className="loading">
                    <div className="spinner" />
                </div>
            </div>
        );
    }

    const { totals } = data;
    const generation = totals.solar_kw + totals.wind_kw;
    const isExporting = totals.net_position < 0;

    return (
        <div className="card">
            <div className="card-header">
                <h3 className="card-title">
                    <Zap size={18} />
                    System Energy Flow
                </h3>
                <span style={{
                    fontSize: '0.75rem',
                    color: isExporting ? 'var(--accent-success)' : 'var(--accent-warning)'
                }}>
                    {isExporting ? '📤 Net Exporter' : '📥 Net Importer'}
                </span>
            </div>

            <div className="energy-flow">
                {/* Solar */}
                <div className="flow-node">
                    <div className="flow-icon solar">
                        <Sun size={24} />
                    </div>
                    <div className="flow-value" style={{ color: '#f97316' }}>
                        {totals.solar_kw.toFixed(1)} kW
                    </div>
                    <div className="flow-label">Solar</div>
                </div>

                <div className={`flow-connector ${totals.solar_kw > 0 ? 'active' : ''}`} />

                {/* Wind */}
                <div className="flow-node">
                    <div className="flow-icon wind">
                        <Wind size={24} />
                    </div>
                    <div className="flow-value" style={{ color: '#06b6d4' }}>
                        {totals.wind_kw.toFixed(1)} kW
                    </div>
                    <div className="flow-label">Wind</div>
                </div>

                <div className={`flow-connector ${totals.wind_kw > 0 ? 'active' : ''}`} />

                {/* Central Hub */}
                <div className="flow-node">
                    <div className="flow-icon battery" style={{
                        width: '56px',
                        height: '56px',
                        background: generation >= totals.load_kw
                            ? 'rgba(16, 185, 129, 0.2)'
                            : 'rgba(245, 158, 11, 0.2)',
                        border: '2px solid',
                        borderColor: generation >= totals.load_kw
                            ? 'var(--accent-success)'
                            : 'var(--accent-warning)'
                    }}>
                        <Building2 size={28} />
                    </div>
                    <div className="flow-value">
                        {generation.toFixed(1)} kW
                    </div>
                    <div className="flow-label">Generation</div>
                </div>

                <div className={`flow-connector active`} />

                {/* Load */}
                <div className="flow-node">
                    <div className="flow-icon load">
                        <Zap size={24} />
                    </div>
                    <div className="flow-value" style={{ color: '#f59e0b' }}>
                        {totals.load_kw.toFixed(1)} kW
                    </div>
                    <div className="flow-label">Load</div>
                </div>
            </div>

            {/* Per-microgrid breakdown */}
            <div style={{
                marginTop: '1.5rem',
                display: 'grid',
                gridTemplateColumns: 'repeat(3, 1fr)',
                gap: '1rem'
            }}>
                {data.microgrids.map((mg) => (
                    <div key={mg.microgrid_id} style={{
                        padding: '0.75rem',
                        background: 'var(--glass-bg)',
                        borderRadius: 'var(--radius-sm)',
                        textAlign: 'center'
                    }}>
                        <div style={{ fontWeight: 600, marginBottom: '0.5rem' }}>{mg.name}</div>
                        <div style={{ display: 'flex', justifyContent: 'space-around', fontSize: '0.75rem' }}>
                            <div>
                                <div style={{ color: '#f97316' }}>☀️ {mg.solar_kw.toFixed(1)}</div>
                            </div>
                            <div>
                                <div style={{ color: '#06b6d4' }}>🌪️ {mg.wind_kw.toFixed(1)}</div>
                            </div>
                            <div>
                                <div style={{ color: '#f59e0b' }}>⚡ {mg.load_kw.toFixed(1)}</div>
                            </div>
                        </div>
                        <div style={{
                            marginTop: '0.5rem',
                            fontSize: '0.75rem',
                            color: mg.net_position < 0 ? 'var(--accent-success)' : 'var(--accent-warning)'
                        }}>
                            Net: {mg.net_position > 0 ? '+' : ''}{mg.net_position.toFixed(1)} kW
                        </div>
                    </div>
                ))}
            </div>
        </div>
    );
}
