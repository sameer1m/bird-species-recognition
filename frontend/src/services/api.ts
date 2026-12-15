import type {
  BiodiversityResponse,
  DashboardResponse,
  EvaluationResponse,
  HealthResponse,
  HistoryRecord,
  IdentificationResult,
  SpeciesInfo,
} from '../types/api';

async function fetchJson<T>(url: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(url, init);
  if (!resp.ok) {
    const txt = await resp.text();
    throw new Error(txt || `HTTP ${resp.status}`);
  }
  return resp.json() as Promise<T>;
}

export const api = {
  health: () => fetchJson<HealthResponse>('/api/health'),

  identify: async (files: File[], threshold?: number): Promise<{ threshold_used: number; count: number; results: IdentificationResult[] }> => {
    const form = new FormData();
    files.forEach((f) => form.append('files', f));
    if (threshold !== undefined) {
      form.append('confidence_threshold', String(threshold));
    }
    return fetchJson('/api/identify', { method: 'POST', body: form });
  },

  species: (q = '', category = 'All', scope = 'All', iucn = 'All', continent = 'All', featuredOnly = false) => {
    const params = new URLSearchParams({
      q,
      category,
      scope,
      iucn,
      continent,
      featured_only: featuredOnly ? 'true' : 'false',
      limit: '90',
    });
    return fetchJson<{ total: number; matched_total?: number; count: number; species: SpeciesInfo[] }>(`/api/species?${params}`);
  },

  singlePdfUrl: (analysisId: string) => `/api/history/${encodeURIComponent(analysisId)}/pdf`,

  dashboard: () => fetchJson<DashboardResponse>('/api/dashboard'),

  biodiversity: () => fetchJson<BiodiversityResponse>('/api/biodiversity'),

  history: (q = '', species = 'All', status = 'All') => {
    const params = new URLSearchParams({ q, species, status });
    return fetchJson<{
      total: number;
      count: number;
      available_species: string[];
      available_statuses: string[];
      records: HistoryRecord[];
    }>(`/api/history?${params}`);
  },

  deleteHistoryItem: (analysisId: string) =>
    fetchJson<{ deleted: boolean }>(`/api/history/${encodeURIComponent(analysisId)}`, { method: 'DELETE' }),

  clearHistory: () =>
    fetchJson<{ cleared: boolean; deleted_count: number }>('/api/history?confirm=true', { method: 'DELETE' }),

  evaluation: () => fetchJson<EvaluationResponse>('/api/evaluation'),
};
