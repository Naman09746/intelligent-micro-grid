/**
 * Alerts panel component
 */
import { AlertTriangle, AlertCircle, Info, CheckCircle, Bell } from 'lucide-react';
import type { Alert, AlertSummary } from '../types';

interface AlertsPanelProps {
    alerts: Alert[];
    summary?: AlertSummary;
}

export function AlertsPanel({ alerts, summary }: AlertsPanelProps) {
    return (
        <div className="card">
            <div className="card-header">
                <h3 className="card-title">
                    <Bell size={18} />
                    System Alerts
                </h3>
                {summary && (
                    <div style={{ display: 'flex', gap: '0.5rem' }}>
                        {summary.critical > 0 && (
                            <span style={{
                                background: 'rgba(239, 68, 68, 0.2)',
                                color: 'var(--accent-danger)',
                                padding: '0.125rem 0.5rem',
                                borderRadius: '9999px',
                                fontSize: '0.75rem',
                                fontWeight: 600
                            }}>
                                {summary.critical} Critical
                            </span>
                        )}
                        {summary.high > 0 && (
                            <span style={{
                                background: 'rgba(245, 158, 11, 0.2)',
                                color: 'var(--accent-warning)',
                                padding: '0.125rem 0.5rem',
                                borderRadius: '9999px',
                                fontSize: '0.75rem',
                                fontWeight: 600
                            }}>
                                {summary.high} High
                            </span>
                        )}
                    </div>
                )}
            </div>

            <div style={{ maxHeight: '350px', overflowY: 'auto' }}>
                {alerts.length === 0 ? (
                    <div className="empty-state" style={{ padding: '2rem' }}>
                        <CheckCircle size={32} style={{ color: 'var(--accent-success)', marginBottom: '0.5rem' }} />
                        <p style={{ color: 'var(--accent-success)' }}>All systems operational</p>
                    </div>
                ) : (
                    alerts.slice(0, 10).map((alert, index) => (
                        <AlertItem key={index} alert={alert} />
                    ))
                )}
            </div>
        </div>
    );
}

interface AlertItemProps {
    alert: Alert;
}

function AlertItem({ alert }: AlertItemProps) {
    const getIcon = (severity: string) => {
        switch (severity) {
            case 'critical': return <AlertTriangle size={14} />;
            case 'high': return <AlertCircle size={14} />;
            case 'medium': return <Info size={14} />;
            default: return <CheckCircle size={14} />;
        }
    };

    const getMicrogridName = (id?: string) => {
        if (!id) return 'System';
        const names: Record<string, string> = {
            'microgrid_A': 'Alpha',
            'microgrid_B': 'Beta',
            'microgrid_C': 'Gamma'
        };
        return names[id] || id;
    };

    const formatTime = (timestamp?: string) => {
        if (!timestamp) return '';
        const date = new Date(timestamp);
        return date.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });
    };

    return (
        <div className={`alert-item ${alert.severity}`}>
            <div className={`alert-icon ${alert.severity}`}>
                {getIcon(alert.severity)}
            </div>
            <div className="alert-content">
                <div className="alert-message">{alert.message}</div>
                <div className="alert-meta">
                    <span>{getMicrogridName(alert.microgrid_id)}</span>
                    {alert.timestamp && (
                        <>
                            <span style={{ margin: '0 0.5rem' }}>•</span>
                            <span>{formatTime(alert.timestamp)}</span>
                        </>
                    )}
                    {alert.source && (
                        <>
                            <span style={{ margin: '0 0.5rem' }}>•</span>
                            <span style={{ textTransform: 'capitalize' }}>{alert.source.replace('_', ' ')}</span>
                        </>
                    )}
                </div>
            </div>
            {alert.confidence && (
                <div style={{
                    fontSize: '0.7rem',
                    color: 'var(--text-muted)',
                    whiteSpace: 'nowrap'
                }}>
                    {(alert.confidence * 100).toFixed(0)}% conf.
                </div>
            )}
        </div>
    );
}

// Mini alert summary for header
interface AlertBadgeProps {
    summary: AlertSummary;
}

export function AlertBadge({ summary }: AlertBadgeProps) {
    if (summary.total === 0) {
        return (
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.25rem', color: 'var(--accent-success)' }}>
                <CheckCircle size={14} />
                <span style={{ fontSize: '0.75rem' }}>All Clear</span>
            </div>
        );
    }

    return (
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            {summary.critical > 0 && (
                <span style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '0.25rem',
                    background: 'rgba(239, 68, 68, 0.2)',
                    color: 'var(--accent-danger)',
                    padding: '0.25rem 0.5rem',
                    borderRadius: '9999px',
                    fontSize: '0.75rem',
                    fontWeight: 600
                }}>
                    <AlertTriangle size={12} />
                    {summary.critical}
                </span>
            )}
            {summary.high > 0 && (
                <span style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '0.25rem',
                    background: 'rgba(245, 158, 11, 0.2)',
                    color: 'var(--accent-warning)',
                    padding: '0.25rem 0.5rem',
                    borderRadius: '9999px',
                    fontSize: '0.75rem',
                    fontWeight: 600
                }}>
                    <AlertCircle size={12} />
                    {summary.high}
                </span>
            )}
        </div>
    );
}
