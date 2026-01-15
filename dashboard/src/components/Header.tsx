/**
 * Header component with system status and navigation
 */
import { Zap, Activity, TrendingUp, Bell } from 'lucide-react';
import type { SystemStatus, AlertSummary } from '../types';

interface HeaderProps {
    systemStatus?: SystemStatus;
    alertSummary?: AlertSummary;
    onRefresh: () => void;
}

export function Header({ systemStatus, alertSummary, onRefresh }: HeaderProps) {
    const status = systemStatus?.status || 'healthy';
    const health = systemStatus?.overall_health || 100;

    return (
        <header className="header">
            <div className="header-content">
                <div className="header-left">
                    <div className="logo">
                        <div className="logo-icon">
                            <Zap size={24} />
                        </div>
                        <span className="logo-text">MicroGrid AI</span>
                    </div>
                </div>

                <div className="header-right">
                    {/* System Health */}
                    <div className="status-indicator">
                        <span className={`status-dot ${status}`} />
                        <span style={{ fontSize: '0.875rem' }}>
                            System {status.charAt(0).toUpperCase() + status.slice(1)}
                        </span>
                        <span style={{ fontWeight: 600, marginLeft: '0.5rem' }}>
                            {health.toFixed(0)}%
                        </span>
                    </div>

                    {/* Quick Stats */}
                    <div className="status-indicator">
                        <Activity size={16} />
                        <span style={{ fontSize: '0.875rem' }}>
                            {systemStatus?.active_microgrids || 3} Microgrids
                        </span>
                    </div>

                    {/* Trading Activity */}
                    <div className="status-indicator">
                        <TrendingUp size={16} />
                        <span style={{ fontSize: '0.875rem' }}>
                            {systemStatus?.recent_trades || 0} Trades
                        </span>
                    </div>

                    {/* Alerts */}
                    {alertSummary && alertSummary.total > 0 && (
                        <div className="status-indicator" style={{
                            borderColor: alertSummary.critical > 0 ? 'var(--accent-danger)' : 'var(--glass-border)'
                        }}>
                            <Bell size={16} />
                            <span style={{ fontSize: '0.875rem' }}>
                                {alertSummary.total} Alerts
                            </span>
                            {alertSummary.critical > 0 && (
                                <span style={{
                                    background: 'var(--accent-danger)',
                                    color: 'white',
                                    padding: '0.125rem 0.5rem',
                                    borderRadius: '9999px',
                                    fontSize: '0.75rem',
                                    fontWeight: 600
                                }}>
                                    {alertSummary.critical}
                                </span>
                            )}
                        </div>
                    )}

                    {/* Refresh Button */}
                    <button className="btn btn-secondary" onClick={onRefresh}>
                        Refresh
                    </button>
                </div>
            </div>
        </header>
    );
}
