const WORKER_API_URL = process.env.WORKER_API_URL ?? "http://localhost:8000";

export async function fetchWorker<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${WORKER_API_URL}${path}`, {
    ...init,
    next: { revalidate: 60 },
  });

  if (!response.ok) {
    throw new Error(`Worker API error: ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export type EntityListItem = {
  slug: string;
  name: string;
  market_cap_usd: number;
  composite_score: number;
  demand_score: number;
  velocity: number;
  posting_count: number;
  sources: string[];
  window_days: number;
  methodology_version: string;
  median_salary_usd: number | null;
  average_salary_usd: number | null;
  computed_at: string;
};

export type EntityListResponse = {
  entityType: string;
  items: EntityListItem[];
};

export type MarketCapResponse = {
  entityType: string;
  slug: string;
  name: string;
  marketCapUsd: number;
  compositeScore: number;
  demandScore: number;
  velocity: number;
  postingCount30d: number;
  methodologyVersion: string;
  sources: string[];
  medianSalaryUsd: number | null;
  averageSalaryUsd: number | null;
  updatedAt: string;
};

export type IngestionRun = {
  id: string;
  connector: string;
  startedAt: string | null;
  finishedAt: string | null;
  postingsFetched: number;
  postingsInserted: number;
  status: string;
  errorMessage: string | null;
};

export type IngestionRunsResponse = {
  runs: IngestionRun[];
};

function toNumber(value: number | string | null | undefined): number {
  if (typeof value === "number") {
    return Number.isFinite(value) ? value : 0;
  }
  if (typeof value === "string") {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : 0;
  }
  return 0;
}

export function formatUsd(value: number | string | null | undefined): string {
  const numericValue = toNumber(value);
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    notation: numericValue >= 1_000_000 ? "compact" : "standard",
    maximumFractionDigits: 1,
  }).format(numericValue);
}

export function formatScore(value: number | string | null | undefined): string {
  return toNumber(value).toFixed(2);
}
