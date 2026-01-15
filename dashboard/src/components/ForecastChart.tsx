/**
 * Forecast chart component using Recharts
 */
import {
    LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
    ResponsiveContainer, Legend
} from 'recharts';
import type { ForecastData } from '../types';

interface ForecastChartProps {
    forecast: ForecastData;
    showLegend?: boolean;
}

export function ForecastChart({ forecast, showLegend = true }: ForecastChartProps) {
    // Transform data for Recharts
    const data = forecast.timestamps.map((timestamp, i) => ({
        time: new Date(timestamp).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' }),
        hour: new Date(timestamp).getHours(),
        load: forecast.load_forecast[i],
        solar: forecast.solar_forecast[i],
        wind: forecast.wind_forecast[i],
        net: forecast.net_load_forecast?.[i] ?? (forecast.load_forecast[i] - forecast.solar_forecast[i] - forecast.wind_forecast[i])
    }));

    return (
        <div className="chart-container">
            <ResponsiveContainer width="100%" height="100%">
                <LineChart data={data} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                    <XAxis
                        dataKey="time"
                        stroke="#6b7280"
                        tick={{ fill: '#9ca3af', fontSize: 11 }}
                    />
                    <YAxis
                        stroke="#6b7280"
                        tick={{ fill: '#9ca3af', fontSize: 11 }}
                        label={{ value: 'kW', angle: -90, position: 'insideLeft', fill: '#9ca3af' }}
                    />
                    <Tooltip
                        contentStyle={{
                            backgroundColor: 'rgba(17, 24, 39, 0.95)',
                            border: '1px solid rgba(255,255,255,0.1)',
                            borderRadius: '8px',
                            color: '#f9fafb'
                        }}
                        formatter={(value, name) => [
                            `${(value as number)?.toFixed(1) ?? 0} kW`,
                            String(name).charAt(0).toUpperCase() + String(name).slice(1)
                        ]}
                    />
                    {showLegend && (
                        <Legend
                            wrapperStyle={{ color: '#9ca3af' }}
                            formatter={(value) => <span style={{ color: '#9ca3af' }}>{value.charAt(0).toUpperCase() + value.slice(1)}</span>}
                        />
                    )}
                    <Line
                        type="monotone"
                        dataKey="load"
                        stroke="#f59e0b"
                        strokeWidth={2}
                        dot={false}
                        activeDot={{ r: 4 }}
                    />
                    <Line
                        type="monotone"
                        dataKey="solar"
                        stroke="#f97316"
                        strokeWidth={2}
                        dot={false}
                        activeDot={{ r: 4 }}
                    />
                    <Line
                        type="monotone"
                        dataKey="wind"
                        stroke="#06b6d4"
                        strokeWidth={2}
                        dot={false}
                        activeDot={{ r: 4 }}
                    />
                </LineChart>
            </ResponsiveContainer>
        </div>
    );
}

interface PriceChartProps {
    forecast: ForecastData;
}

export function PriceChart({ forecast }: PriceChartProps) {
    const data = forecast.timestamps.map((timestamp, i) => ({
        time: new Date(timestamp).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' }),
        price: forecast.price_forecast[i]
    }));

    return (
        <div className="chart-container-sm">
            <ResponsiveContainer width="100%" height="100%">
                <LineChart data={data} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                    <XAxis
                        dataKey="time"
                        stroke="#6b7280"
                        tick={{ fill: '#9ca3af', fontSize: 10 }}
                    />
                    <YAxis
                        stroke="#6b7280"
                        tick={{ fill: '#9ca3af', fontSize: 10 }}
                        label={{ value: '$/kWh', angle: -90, position: 'insideLeft', fill: '#9ca3af', fontSize: 10 }}
                    />
                    <Tooltip
                        contentStyle={{
                            backgroundColor: 'rgba(17, 24, 39, 0.95)',
                            border: '1px solid rgba(255,255,255,0.1)',
                            borderRadius: '8px',
                            color: '#f9fafb'
                        }}
                        formatter={(value) => [`$${(value as number)?.toFixed(2) ?? 0}/kWh`, 'Price']}
                    />
                    <Line
                        type="monotone"
                        dataKey="price"
                        stroke="#8b5cf6"
                        strokeWidth={2}
                        fill="url(#priceGradient)"
                        dot={false}
                        activeDot={{ r: 4 }}
                    />
                </LineChart>
            </ResponsiveContainer>
        </div>
    );
}
