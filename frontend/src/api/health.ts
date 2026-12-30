const API_BASE = "http://127.0.0.1:8765/api/v1";

export interface Health {
  status: "ok";
  engine_version: string;
  schema_version: number;
  active_run_id: string | null;
  model_available: boolean;
}

export async function fetchHealth(signal: AbortSignal): Promise<Health> {
  const response = await fetch(`${API_BASE}/health`, { signal });
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return (await response.json()) as Health;
}
