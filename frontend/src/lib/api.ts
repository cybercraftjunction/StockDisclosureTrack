/** Browser uses same-origin proxy; server calls backend directly in Docker. */
function getApiBase(): string {
  if (typeof window !== "undefined") {
    return "/api/proxy";
  }
  return (
    process.env.API_URL ||
    process.env.BACKEND_URL ||
    "http://backend:8000/api/v1"
  );
}

async function fetchApi<T>(path: string, init?: RequestInit): Promise<T> {
  const base = getApiBase();
  const res = await fetch(`${base}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
    next: { revalidate: 60 },
  });
  if (!res.ok) {
    throw new Error(`API error ${res.status}: ${path}`);
  }
  return res.json();
}

export interface Trade {
  id: number;
  individual_name: string;
  individual_slug: string;
  person_type: string;
  title: string | null;
  organization: string | null;
  ticker: string;
  company_name: string;
  sector: string | null;
  market_cap_category: string | null;
  transaction_type: string;
  amount_min: string | null;
  amount_max: string | null;
  estimated_value: string | null;
  transaction_date: string;
  disclosure_date: string;
  disclosure_lag_days: number | null;
  source_url: string | null;
}

export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface Individual {
  id: number;
  slug: string;
  full_name: string;
  person_type: string;
  title: string | null;
  party: string | null;
  state: string | null;
  transparency_score: string | null;
  avg_disclosure_lag_days: string | null;
  win_rate: string | null;
  organization?: { name: string };
  bio?: string;
  trade_count?: number;
  top_holdings?: { ticker: string; company_name: string; weight_pct: number; sector: string | null }[];
  sector_exposure?: { sector: string; weight_pct: number; trade_count: number }[];
  concentration_score?: number;
  diversification_score?: number;
}

export interface Overview {
  recent_trades: Trade[];
  largest_trades: Trade[];
  trending_individuals: Individual[];
  trades_last_7_days: number;
}

export interface AnalyticsOverview {
  total_trades: number;
  total_individuals: number;
  avg_disclosure_lag_days: number;
  recent_trade_count_7d: number;
  top_sector: string | null;
  performance_leaderboard: {
    rank: number;
    slug: string;
    full_name: string;
    person_type: string;
    metric_value: number;
    metric_label: string;
  }[];
  transparency_rankings: {
    slug: string;
    full_name: string;
    transparency_score: number;
    avg_lag_days: number;
    trade_count: number;
  }[];
  sector_breakdown: {
    sector: string;
    trade_count: number;
    total_estimated_value: number;
    buy_count: number;
    sell_count: number;
    avg_return_30d: number | null;
  }[];
  lag_summary: {
    slug: string;
    full_name: string;
    avg_lag_days: number;
    median_lag_days: number;
  }[];
}

export function getOverview() {
  return fetchApi<Overview>("/overview");
}

export function getTrades(params: Record<string, string | number | undefined> = {}) {
  const q = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== "") q.set(k, String(v));
  });
  return fetchApi<Paginated<Trade>>(`/trades?${q}`);
}

export function getIndividuals(params?: { person_type?: string; search?: string }) {
  const q = new URLSearchParams();
  if (params?.person_type) q.set("person_type", params.person_type);
  if (params?.search) q.set("search", params.search);
  return fetchApi<Individual[]>(`/individuals?${q}`);
}

export function getIndividual(slug: string) {
  return fetchApi<Individual>(`/individuals/${slug}`);
}

export function getIndividualTrades(slug: string, page = 1) {
  return fetchApi<Paginated<Trade>>(`/individuals/${slug}/trades?page=${page}`);
}

export function getAnalytics() {
  return fetchApi<AnalyticsOverview>("/analytics/overview");
}

export function formatCurrency(val: string | number | null) {
  if (val == null) return "—";
  const n = typeof val === "string" ? parseFloat(val) : val;
  if (n >= 1_000_000) return `$${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000) return `$${(n / 1_000).toFixed(0)}K`;
  return `$${n.toFixed(0)}`;
}

export function formatPct(val: number | string | null) {
  if (val == null) return "—";
  return `${Number(val).toFixed(1)}%`;
}
