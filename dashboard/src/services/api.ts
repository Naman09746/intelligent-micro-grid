/**
 * API service for communicating with the microgrid backend
 */
import axios, { type AxiosInstance } from 'axios';
import type {
    SystemStatus,
    MicrogridSummary,
    MicrogridState,
    ForecastData,
    BatteryOptimization,
    TradingData,
    Alert,
    AlertSummary,
    EnergyFlowData,
} from '../types';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

class ApiService {
    private client: AxiosInstance;

    constructor() {
        this.client = axios.create({
            baseURL: API_BASE_URL,
            timeout: 10000,
            headers: {
                'Content-Type': 'application/json',
            },
        });

        // Response interceptor for error handling
        this.client.interceptors.response.use(
            (response) => response,
            (error) => {
                console.error('API Error:', error.response?.data || error.message);
                throw error;
            }
        );
    }

    // System endpoints
    async getSystemStatus(): Promise<SystemStatus> {
        const response = await this.client.get<SystemStatus>('/status');
        return response.data;
    }

    async stepSimulation(hours: number = 1): Promise<{ current_time: string; trades_executed: number }> {
        const response = await this.client.post('/simulation/step', { hours });
        return response.data;
    }

    async resetSimulation(): Promise<{ status: string; current_time: string }> {
        const response = await this.client.post('/simulation/reset');
        return response.data;
    }

    // Microgrid endpoints
    async getMicrogrids(): Promise<MicrogridSummary[]> {
        const response = await this.client.get<MicrogridSummary[]>('/microgrids');
        return response.data;
    }

    async getMicrogrid(id: string): Promise<MicrogridState> {
        const response = await this.client.get<MicrogridState>(`/microgrids/${id}`);
        return response.data;
    }

    async getMicrogridHistory(id: string, hours: number = 24): Promise<{ data: Record<string, unknown>[] }> {
        const response = await this.client.get(`/microgrids/${id}/history`, { params: { hours } });
        return response.data;
    }

    // Forecast endpoints
    async getForecast(microgridId: string, hours: number = 24): Promise<ForecastData> {
        const response = await this.client.get<ForecastData>(
            `/microgrids/${microgridId}/forecast`,
            { params: { hours } }
        );
        return response.data;
    }

    async getAllForecasts(hours: number = 24): Promise<Record<string, ForecastData>> {
        const response = await this.client.get('/forecasts/all', { params: { hours } });
        return response.data;
    }

    // Battery endpoints
    async getBatteryOptimization(microgridId: string): Promise<BatteryOptimization> {
        const response = await this.client.get<BatteryOptimization>(
            `/microgrids/${microgridId}/battery/optimization`
        );
        return response.data;
    }

    async getAllBatteryStatus(): Promise<Record<string, { soc: number; power_kw: number; status: string }>> {
        const response = await this.client.get('/battery/all');
        return response.data;
    }

    // Trading endpoints
    async getTradingOpportunities(): Promise<TradingData> {
        const response = await this.client.get<TradingData>('/trading/opportunities');
        return response.data;
    }

    async executeTrades(): Promise<{ trades_executed: number; trades: unknown[] }> {
        const response = await this.client.post('/trading/execute');
        return response.data;
    }

    async getTradingHistory(hours: number = 24): Promise<TradingData['trading_summary']> {
        const response = await this.client.get('/trading/history', { params: { hours } });
        return response.data;
    }

    // Alert endpoints
    async getAlerts(limit: number = 50, severity?: string): Promise<{ alerts: Alert[]; total: number }> {
        const response = await this.client.get('/alerts', { params: { limit, severity } });
        return response.data;
    }

    async getAlertSummary(): Promise<AlertSummary> {
        const response = await this.client.get<AlertSummary>('/alerts/summary');
        return response.data;
    }

    // Analytics endpoints
    async getEnergyFlow(): Promise<EnergyFlowData> {
        const response = await this.client.get<EnergyFlowData>('/analytics/energy-flow');
        return response.data;
    }

    async getCostAnalytics(): Promise<Record<string, unknown>> {
        const response = await this.client.get('/analytics/costs');
        return response.data;
    }
}

export const api = new ApiService();
export default api;
