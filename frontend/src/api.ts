const defaultApiBase = import.meta.env.DEV
  ? "http://127.0.0.1:8004"
  : "https://autonomous-ai-blockchain-agent-api-emau.onrender.com";

export const API_BASE = (import.meta.env.VITE_API_BASE_URL || defaultApiBase).replace(/\/$/, "");

export type Readiness = {
  status: string;
  services: { database: boolean; redis: boolean };
};

export type ChainStatus = {
  network: string;
  connected: boolean;
  chain_id: number;
  block_number: number | null;
  gas_price_gwei: number | null;
  infrastructure: Readiness;
};

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

export async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(API_BASE + path, { ...init, cache: "no-store" });
  if (!response.ok) {
    throw new ApiError(response.status, "HTTP " + response.status);
  }
  return (await response.json()) as T;
}

export async function runResearch(query: string, apiKey: string, multi: boolean): Promise<unknown> {
  return fetchJson<unknown>(multi ? "/api/v1/agents/multi" : "/api/v1/agents/research", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-Agent-API-Key": apiKey,
    },
    body: JSON.stringify({ query }),
  });
}
