const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';

export interface Company {
  symbol: string;
  name: string;
  sector: string | null;
  total_esg_risk_score: number | null;
}

export interface CompanyDetail extends Company {
  industry: string | null;
  environment_risk_score: number | null;
  social_risk_score: number | null;
  governance_risk_score: number | null;
  controversy_score: number | null;
  controversy_level: string | null;
  esg_risk_level: string | null;
}

export interface SectorAverage {
  sector: string;
  avg_esg_score: number;
  company_count: number;
}

export interface ControversyCompany {
  symbol: string;
  name: string;
  controversy_score: number;
  controversy_level: string | null;
}

export interface UtilityPeerData {
  year: number;
  years: number[];
  sources: Record<string, string>;
  companies: Array<{
    ticker: string;
    name: string;
    cik: string;
    sec_filings_url: string;
    attributed_emissions_tco2e: number | null;
    peer_count: number;
    peer_median_tco2e: number | null;
    facilities: Array<{
      facility_id: number;
      name: string;
      ownership_percent: number;
      direct_emissions_tco2e: number;
    }>;
  }>;
}

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
}

export interface RiskInputs {
  environment_risk_score: number;
  social_risk_score: number;
  governance_risk_score: number;
  controversy_score: number;
  full_time_employees: number;
}

export type RiskTier = 'Low' | 'Medium' | 'High';

export interface RiskPrediction {
  risk_level: RiskTier;
  confidence: number;
  probabilities: Record<RiskTier, number>;
}

export class ApiError extends Error {
  constructor(message: string, readonly status?: number) {
    super(message);
  }
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(new URL(path, API_URL), options);
  } catch {
    if (options?.signal?.aborted) {
      throw options.signal.reason;
    }
    throw new ApiError('Unable to connect to the ESG API.');
  }

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = typeof data?.detail === 'string' ? data.detail : undefined;
    throw new ApiError(detail ?? (response.status === 429 ? 'Too many requests. Try again in a minute.' : `The API returned HTTP ${response.status}.`), response.status);
  }
  if (data === null) {
    throw new ApiError('The ESG API returned an unreadable response.', response.status);
  }
  return data as T;
}

export const api = {
  getTopCompanies: (signal?: AbortSignal) =>
    request<Company[]>('/api/analytics/companies/top?limit=100', { signal }),

  getCompanyDetail: (symbol: string, signal?: AbortSignal) =>
    request<CompanyDetail>(`/api/analytics/companies/${encodeURIComponent(symbol)}`, { signal }),

  searchCompanies: (query: string, signal?: AbortSignal) =>
    request<Company[]>(`/api/analytics/companies/search?${new URLSearchParams({ q: query, limit: '50' })}`, { signal }),

  getSectorAverages: (signal?: AbortSignal) =>
    request<SectorAverage[]>('/api/analytics/sectors/average', { signal }),

  getUtilityPeers: (year?: number, signal?: AbortSignal) =>
    request<UtilityPeerData>(year ? `/api/analytics/utilities/peers?year=${year}` : '/api/analytics/utilities/peers', { signal }),

  getControversies: (minimum: number, signal?: AbortSignal) =>
    request<ControversyCompany[]>(`/api/analytics/companies/high-controversy?min_score=${minimum}`, { signal }),

  predictRisk: (inputs: RiskInputs) =>
    request<RiskPrediction>('/api/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(inputs),
    }),

  getPredictionStatus: (signal?: AbortSignal) =>
    request<{ status: 'loaded' | 'not_loaded' | 'incompatible' }>('/api/predict/model/info', { signal }),

  sendChatMessage: (message: string, company: string | undefined, history: ChatMessage[]) =>
    request<{ success: boolean; response: string }>('/api/agents/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, company, history }),
    }),
};
