/**
 * System overview cards
 */
import { Sun, Wind, Zap, Activity } from 'lucide-react';
import type { SystemStatus } from '../types';

interface SystemOverviewProps {
    status?: SystemStatus;
}

export function SystemOverview({ status }: SystemOverviewProps) {
    if (!status) {
        return (
            <div className="grid grid-cols-4">
                {[1, 2, 3, 4].map((i) => (
                    <div key={i} className="card">
                        <div className="loading">
                            <div className="spinner" />
                        </div>
                    </div>
                ))}
            </div>
        );
    }

    const cards = [
        {
            title: 'Total Solar',
            value: status.total_solar_kw,
            unit: 'kW',
            icon: Sun,
            color: '#f97316',
            gradient: 'linear-gradient(135deg, #f97316 0%, #fbbf24 100%)'
        },
        {
            title: 'Total Wind',
            value: status.total_wind_kw,
            unit: 'kW',
            icon: Wind,
            color: '#06b6d4',
            gradient: 'linear-gradient(135deg, #06b6d4 0%, #22d3ee 100%)'
        },
        {
            title: 'Total Load',
            value: status.total_load_kw,
            unit: 'kW',
            icon: Zap,
            color: '#f59e0b',
            gradient: 'linear-gradient(135deg, #f59e0b 0%, #fbbf24 100%)'
        },
        {
            title: 'Self Sufficiency',
            value: Math.min(status.self_sufficiency, 100),
            unit: '%',
            icon: Activity,
            color: '#10b981',
            gradient: 'linear-gradient(135deg, #10b981 0%, #34d399 100%)'
        }
    ];

    return (
        <div className="grid grid-cols-4">
            {cards.map((card, index) => (
                <OverviewCard key={index} {...card} />
            ))}
        </div>
    );
}

interface OverviewCardProps {
    title: string;
    value: number;
    unit: string;
    icon: React.ComponentType<{ size: number }>;
    color: string;
    gradient: string;
}

function OverviewCard({ title, value, unit, icon: Icon, color, gradient }: OverviewCardProps) {
    return (
        <div className="card" style={{ position: 'relative', overflow: 'hidden' }}>
            {/* Background Glow */}
            <div style={{
                position: 'absolute',
                top: '-50%',
                right: '-20%',
                width: '150px',
                height: '150px',
                background: gradient,
                opacity: 0.1,
                borderRadius: '50%',
                filter: 'blur(40px)'
            }} />

            <div className="card-header">
                <span className="card-title" style={{ color: color }}>
                    <Icon size={18} />
                    {title}
                </span>
            </div>

            <div className="card-value" style={{ position: 'relative', zIndex: 1 }}>
                {value.toFixed(1)}
                <span className="metric-unit" style={{ marginLeft: '0.25rem' }}>{unit}</span>
            </div>
        </div>
    );
}

// Additional stat cards
interface StatCardProps {
    title: string;
    value: string | number;
    subtitle?: string;
    icon: React.ComponentType<{ size: number }>;
    trend?: 'up' | 'down' | 'neutral';
    color?: string;
}

export function StatCard({ title, value, subtitle, icon: Icon, trend, color = 'var(--accent-primary)' }: StatCardProps) {
    return (
        <div className="card">
            <div className="card-header">
                <span className="card-title">
                    <span style={{ color }}><Icon size={18} /></span>
                    {title}
                </span>
                {trend && (
                    <span style={{
                        color: trend === 'up' ? 'var(--accent-success)' :
                            trend === 'down' ? 'var(--accent-danger)' : 'var(--text-muted)',
                        fontSize: '0.75rem'
                    }}>
                        {trend === 'up' ? '↑' : trend === 'down' ? '↓' : '→'}
                    </span>
                )}
            </div>
            <div className="card-value">{value}</div>
            {subtitle && <div className="card-subtitle">{subtitle}</div>}
        </div>
    );
}
