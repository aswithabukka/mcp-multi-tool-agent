const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface PlanStep {
  step: number;
  tool: string;
  params: Record<string, unknown>;
  depends_on: number[];
  description: string;
}

export interface ToolResult {
  step: number;
  tool: string;
  status: string;
  latency_ms: number;
  error?: string;
}

export interface ChatResponse {
  response: string;
  plan: PlanStep[];
  tool_results: ToolResult[];
  tool_call_log: Record<string, unknown>[];
  session_id: string;
}

export interface ToolInfo {
  name: string;
  description: string;
  parameters: Record<string, unknown>;
}

export interface HealthStatus {
  server: string;
  url: string;
  status: string;
  latency_ms?: number;
  error?: string;
}

export interface Metrics {
  total_queries: number;
  total_tool_calls: number;
  avg_latency_ms: number;
  error_rate: number;
  tool_call_counts: Record<string, number>;
  recent_calls: Record<string, unknown>[];
}

export async function sendMessage(message: string, sessionId = "default"): Promise<ChatResponse> {
  const res = await fetch(`${API_URL}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, session_id: sessionId }),
  });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export async function fetchTools(): Promise<ToolInfo[]> {
  const res = await fetch(`${API_URL}/api/tools`);
  if (!res.ok) return [];
  return res.json();
}

export async function fetchHealth(): Promise<HealthStatus[]> {
  const res = await fetch(`${API_URL}/api/tools/health`);
  if (!res.ok) return [];
  return res.json();
}

export async function fetchMetrics(): Promise<Metrics> {
  const res = await fetch(`${API_URL}/api/metrics`);
  if (!res.ok) throw new Error("Failed to fetch metrics");
  return res.json();
}

export function createWebSocket(
  onMessage: (event: { type: string; data: unknown }) => void,
): WebSocket {
  const wsUrl = API_URL.replace("http", "ws");
  const ws = new WebSocket(`${wsUrl}/api/chat/stream`);
  ws.onmessage = (event) => {
    const parsed = JSON.parse(event.data);
    onMessage(parsed);
  };
  return ws;
}
