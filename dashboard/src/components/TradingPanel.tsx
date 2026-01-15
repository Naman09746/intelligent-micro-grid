/**
 * Trading opportunities panel component
 */
import { ArrowRight, TrendingUp, DollarSign, Zap } from 'lucide-react';
import type { TradingData, TradeOpportunity } from '../types';

interface TradingPanelProps {
    tradingData?: TradingData;
    onExecuteTrades?: () => void;
}

export function TradingPanel({ tradingData, onExecuteTrades }: TradingPanelProps) {
    if (!tradingData) {
        return (
            <div className="card">
                <div className="card-header">
                    <h3 className="card-title">
                        <TrendingUp size={18} />
                        Trading Opportunities
                    </h3>
                </div>
                <div className="empty-state">
                    <p>Loading trading data...</p>
                </div>
            </div>
        );
    }

    const { opportunities, trading_summary } = tradingData;

    return (
        <div className="card card-trading">
            <div className="card-header">
                <h3 className="card-title">
                    <TrendingUp size={18} />
                    Trading Opportunities
                </h3>
                {opportunities.length > 0 && (
                    <button className="btn btn-success" onClick={onExecuteTrades}>
                        Execute All
                    </button>
                )}
            </div>

            {/* Trading Summary */}
            <div style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(3, 1fr)',
                gap: '1rem',
                marginBottom: '1rem',
                padding: '1rem',
                background: 'var(--glass-bg)',
                borderRadius: 'var(--radius-md)'
            }}>
                <div className="metric">
                    <span className="metric-label">24h Trades</span>
                    <span className="metric-value success">
                        {trading_summary.total_trades}
                    </span>
                </div>
                <div className="metric">
                    <span className="metric-label">Volume</span>
                    <span className="metric-value">
                        {trading_summary.total_energy_kwh.toFixed(1)}
                        <span className="metric-unit">kWh</span>
                    </span>
                </div>
                <div className="metric">
                    <span className="metric-label">Value</span>
                    <span className="metric-value success">
                        <DollarSign size={16} />
                        {trading_summary.total_value.toFixed(2)}
                    </span>
                </div>
            </div>

            {/* Opportunities List */}
            <div style={{ maxHeight: '300px', overflowY: 'auto' }}>
                {opportunities.length === 0 ? (
                    <div className="empty-state" style={{ padding: '1rem' }}>
                        <Zap size={32} style={{ opacity: 0.5, marginBottom: '0.5rem' }} />
                        <p>No trading opportunities at this time</p>
                    </div>
                ) : (
                    opportunities.map((opp, index) => (
                        <TradeOpportunityCard key={index} opportunity={opp} />
                    ))
                )}
            </div>
        </div>
    );
}

interface TradeOpportunityCardProps {
    opportunity: TradeOpportunity;
}

function TradeOpportunityCard({ opportunity }: TradeOpportunityCardProps) {
    const getMicrogridName = (id: string) => {
        const names: Record<string, string> = {
            'microgrid_A': 'Alpha',
            'microgrid_B': 'Beta',
            'microgrid_C': 'Gamma'
        };
        return names[id] || id;
    };

    return (
        <div className="trade-opportunity">
            <div className="trade-flow">
                <span className="trade-microgrid" style={{ color: '#10b981' }}>
                    {getMicrogridName(opportunity.seller_id)}
                </span>
                <ArrowRight size={16} className="trade-arrow" />
                <span className="trade-microgrid" style={{ color: '#3b82f6' }}>
                    {getMicrogridName(opportunity.buyer_id)}
                </span>
            </div>
            <div className="trade-details">
                <div className="trade-energy">
                    {opportunity.energy_kwh.toFixed(1)} kWh
                </div>
                <div className="trade-price">
                    ${opportunity.suggested_price.toFixed(2)}/kWh
                </div>
                <div style={{ fontSize: '0.7rem', color: 'var(--accent-success)' }}>
                    Saves ${opportunity.buyer_savings.toFixed(2)}
                </div>
            </div>
        </div>
    );
}

// Recent trades list
interface RecentTradesProps {
    trades: TradingData['trading_summary']['recent_trades'];
}

export function RecentTrades({ trades }: RecentTradesProps) {
    if (!trades || trades.length === 0) {
        return null;
    }

    const getMicrogridName = (id: string) => {
        const names: Record<string, string> = {
            'microgrid_A': 'Alpha',
            'microgrid_B': 'Beta',
            'microgrid_C': 'Gamma'
        };
        return names[id] || id;
    };

    return (
        <div className="card">
            <div className="card-header">
                <h3 className="card-title">Recent Trades</h3>
            </div>
            <div style={{ maxHeight: '200px', overflowY: 'auto' }}>
                {trades.slice(0, 5).map((trade) => (
                    <div key={trade.id} style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        padding: '0.5rem',
                        borderBottom: '1px solid var(--glass-border)'
                    }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>{trade.id}</span>
                            <span>{getMicrogridName(trade.seller)}</span>
                            <ArrowRight size={12} style={{ color: 'var(--accent-success)' }} />
                            <span>{getMicrogridName(trade.buyer)}</span>
                        </div>
                        <div style={{ textAlign: 'right' }}>
                            <div style={{ fontSize: '0.875rem', fontWeight: 600 }}>{trade.energy.toFixed(1)} kWh</div>
                            <div style={{ fontSize: '0.75rem', color: 'var(--accent-success)' }}>${trade.value.toFixed(2)}</div>
                        </div>
                    </div>
                ))}
            </div>
        </div>
    );
}
