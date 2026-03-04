"use client";

import { useEffect, useState } from "react";
import { fetchMetrics, fetchHealth, type Metrics, type HealthStatus } from "@/lib/api";
import { ToolCallBarChart, ToolCallPieChart } from "@/components/MetricsChart";

export default function DashboardPage() {
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [health, setHealth] = useState<HealthStatus[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      try {
        const [m, h] = await Promise.all([fetchMetrics(), fetchHealth()]);
        setMetrics(m);
        setHealth(h);
      } catch {
        // API not available
      }
      setLoading(false);
    }
    load();
    // Auto-refresh every 10 seconds
    const interval = setInterval(load, 10000);
    return () => clearInterval(interval);
  }, []);

  if (loading) {
    return (
      <div className="max-w-6xl mx-auto px-4 py-8">
        <div className="animate-pulse space-y-4">
          <div className="h-8 bg-gray-200 rounded w-64" />
          <div className="grid grid-cols-4 gap-4">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="h-24 bg-gray-100 rounded-xl" />
            ))}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto px-4 py-8">
      <h1 className="text-2xl font-bold mb-2">Observability Dashboard</h1>
      <p className="text-[var(--muted)] mb-6">
        Real-time monitoring of tool calls, latency, and error rates
      </p>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-8">
        <div className="bg-[var(--surface)] border border-[var(--border)] rounded-xl p-4">
          <p className="text-xs text-[var(--muted)] mb-1">Total Queries</p>
          <p className="text-2xl font-bold">{metrics?.total_queries || 0}</p>
        </div>
        <div className="bg-[var(--surface)] border border-[var(--border)] rounded-xl p-4">
          <p className="text-xs text-[var(--muted)] mb-1">Tool Calls</p>
          <p className="text-2xl font-bold">{metrics?.total_tool_calls || 0}</p>
        </div>
        <div className="bg-[var(--surface)] border border-[var(--border)] rounded-xl p-4">
          <p className="text-xs text-[var(--muted)] mb-1">Avg Latency</p>
          <p className="text-2xl font-bold">
            {metrics?.avg_latency_ms ? `${Math.round(metrics.avg_latency_ms)}ms` : "—"}
          </p>
        </div>
        <div className="bg-[var(--surface)] border border-[var(--border)] rounded-xl p-4">
          <p className="text-xs text-[var(--muted)] mb-1">Error Rate</p>
          <p className={`text-2xl font-bold ${(metrics?.error_rate || 0) > 0.1 ? "text-red-600" : "text-green-600"}`}>
            {metrics?.error_rate ? `${(metrics.error_rate * 100).toFixed(1)}%` : "0%"}
          </p>
        </div>
      </div>

      {/* Server Health */}
      <div className="bg-[var(--surface)] border border-[var(--border)] rounded-xl p-6 mb-8">
        <h2 className="text-lg font-semibold mb-4">MCP Server Health</h2>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          {health.map((h) => (
            <div
              key={h.server}
              className={`rounded-lg p-3 border ${
                h.status === "healthy"
                  ? "bg-green-50 border-green-200"
                  : "bg-red-50 border-red-200"
              }`}
            >
              <div className="flex items-center gap-2">
                <span
                  className={`w-3 h-3 rounded-full ${
                    h.status === "healthy" ? "bg-green-500" : "bg-red-500"
                  }`}
                />
                <span className="font-medium capitalize">{h.server}</span>
              </div>
              {h.latency_ms && (
                <p className="text-xs text-[var(--muted)] mt-1">{h.latency_ms}ms</p>
              )}
              {h.error && (
                <p className="text-xs text-red-600 mt-1">{h.error}</p>
              )}
            </div>
          ))}
          {health.length === 0 && (
            <p className="col-span-4 text-[var(--muted)] text-sm">No servers connected</p>
          )}
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
        <div className="bg-[var(--surface)] border border-[var(--border)] rounded-xl p-6">
          <h2 className="text-lg font-semibold mb-4">Tool Call Frequency</h2>
          <ToolCallBarChart data={metrics?.tool_call_counts || {}} />
        </div>
        <div className="bg-[var(--surface)] border border-[var(--border)] rounded-xl p-6">
          <h2 className="text-lg font-semibold mb-4">Tool Distribution</h2>
          <ToolCallPieChart data={metrics?.tool_call_counts || {}} />
        </div>
      </div>

      {/* Recent Tool Calls */}
      <div className="bg-[var(--surface)] border border-[var(--border)] rounded-xl p-6">
        <h2 className="text-lg font-semibold mb-4">Recent Tool Calls</h2>
        {(metrics?.recent_calls || []).length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-[var(--border)]">
                  <th className="text-left py-2 px-3 text-[var(--muted)] font-medium">Node</th>
                  <th className="text-left py-2 px-3 text-[var(--muted)] font-medium">Tool</th>
                  <th className="text-left py-2 px-3 text-[var(--muted)] font-medium">Status</th>
                  <th className="text-right py-2 px-3 text-[var(--muted)] font-medium">Latency</th>
                </tr>
              </thead>
              <tbody>
                {metrics?.recent_calls.slice(-15).reverse().map((call, i) => (
                  <tr key={i} className="border-b border-[var(--border)] last:border-0">
                    <td className="py-2 px-3">{(call as Record<string, unknown>).node as string || "—"}</td>
                    <td className="py-2 px-3 font-mono text-xs">
                      {(call as Record<string, unknown>).tool as string || "—"}
                    </td>
                    <td className="py-2 px-3">
                      <span
                        className={`px-2 py-0.5 rounded-full text-xs ${
                          (call as Record<string, unknown>).status === "success"
                            ? "bg-green-100 text-green-700"
                            : "bg-red-100 text-red-700"
                        }`}
                      >
                        {(call as Record<string, unknown>).status as string}
                      </span>
                    </td>
                    <td className="py-2 px-3 text-right text-[var(--muted)]">
                      {(call as Record<string, unknown>).latency_ms as number || 0}ms
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-[var(--muted)] text-sm">No tool calls recorded yet. Try sending a query.</p>
        )}
      </div>
    </div>
  );
}
