const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';

export type Tier = 'Low' | 'Medium' | 'High';

export interface SectorStats {
  sector: string;
  count: number;
  unrated: number;
  mean: number;
  environment: number;
  social: number;
  governance: number;
}

export interface Insights {
  coverage: { companies: number; rated: number; unrated: number; sectors: number; industries: number };
  average_score: number;
  by_sector: SectorStats[];
  tier_counts: Record<Tier, number>;
  controversy_counts: Record<string, number>;
  risk_by_controversy: Record<string, number>;
  risk_by_size: Record<string, number>;
  industries: Record<string, string[]>;
}

export interface CompanyRow {
  symbol: string;
  name: string;
  sector: string;
  industry: string;
  rated: boolean;
  actual: number | null;
  actual_tier: Tier | null;
  predicted: number;
  predicted_tier: Tier;
  residual: number | null;
}

interface Metric { mean: number; std: number }

export interface ModelCard {
  problem: string;
  model: string;
  hyperparameters: Record<string, number | string | null>;
  beats_sector_baseline: boolean;
  improvement_vs_sector_mean: number;
  features: string[];
  excluded_features: string[];
  data: { companies: number; rated: number; unrated: number; target_mean: number; target_std: number };
  validation: string;
  candidates: Array<{ name: string; baseline: boolean; mae: Metric; rmse: Metric; r2: Metric }>;
  tier_metrics: { labels: Tier[]; accuracy: number; macro_f1: number; high_recall: number; confusion_matrix: number[][] };
  interval: { level: number; low: number; high: number; coverage: number };
  error_by_sector: Array<{ sector: string; count: number; mae: number; sector_mean_mae: number }>;
  feature_importance: Record<string, number>;
  top_terms: Record<'higher_risk' | 'lower_risk', Array<{ term: string; weight: number }>>;
  trained_at: string;
  sklearn_version: string;
}

export interface PredictInput {
  sector: string;
  industry: string;
  employees: number | null;
  description: string;
}

export interface Prediction {
  score: number;
  low: number;
  high: number;
  tier: Tier;
  sector_average: number | null;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, init);
  } catch {
    throw new Error(`Cannot reach the API at ${API_URL}. Is the backend running?`);
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const detail = typeof body?.detail === 'string' ? body.detail : 'Please check your input.';
    throw new Error(`Request failed (${response.status}). ${detail}`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  insights: () => request<Insights>('/api/insights'),
  companies: () => request<CompanyRow[]>('/api/companies'),
  model: () => request<ModelCard>('/api/model'),
  predict: (input: PredictInput) =>
    request<Prediction>('/api/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(input),
    }),
};
