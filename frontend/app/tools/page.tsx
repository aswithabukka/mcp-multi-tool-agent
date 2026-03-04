"use client";

import { useEffect, useState } from "react";
import { fetchTools, fetchHealth, type ToolInfo, type HealthStatus } from "@/lib/api";

export default function ToolsPage() {
  const [tools, setTools] = useState<ToolInfo[]>([]);
  const [health, setHealth] = useState<HealthStatus[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      try {
        const [t, h] = await Promise.all([fetchTools(), fetchHealth()]);
        setTools(t);
        setHealth(h);
      } catch {
        // API not available
      }
      setLoading(false);
    }
    load();
  }, []);

  const getServerStatus = (toolName: string): HealthStatus | undefined => {
    // Map tool name prefix to server
    for (const h of health) {
      if (toolName.toLowerCase().startsWith(h.server)) return h;
    }
    return undefined;
  };

  if (loading) {
    return (
      <div className="max-w-5xl mx-auto px-4 py-8">
        <div className="animate-pulse space-y-4">
          <div className="h-8 bg-gray-200 rounded w-48" />
          <div className="h-64 bg-gray-100 rounded-xl" />
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto px-4 py-8">
      <h1 className="text-2xl font-bold mb-2">MCP Tool Explorer</h1>
      <p className="text-[var(--muted)] mb-6">
        All tools discovered dynamically from connected MCP servers
      </p>

      {/* Server Health */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-8">
        {health.map((h) => (
          <div
            key={h.server}
            className="bg-[var(--surface)] border border-[var(--border)] rounded-xl p-4"
          >
            <div className="flex items-center gap-2 mb-1">
              <span
                className={`w-2.5 h-2.5 rounded-full ${
                  h.status === "healthy" ? "bg-green-500" : "bg-red-500"
                }`}
              />
              <span className="font-medium text-sm capitalize">{h.server}</span>
            </div>
            <p className="text-xs text-[var(--muted)]">
              {h.status === "healthy"
                ? `${h.latency_ms}ms response`
                : h.error || "Unreachable"}
            </p>
          </div>
        ))}
        {health.length === 0 && (
          <div className="col-span-4 text-center py-8 text-[var(--muted)]">
            No MCP servers connected. Start the backend first.
          </div>
        )}
      </div>

      {/* Tools List */}
      <div className="space-y-3">
        {tools.map((tool) => {
          const server = getServerStatus(tool.name);
          return (
            <div
              key={tool.name}
              className="bg-[var(--surface)] border border-[var(--border)] rounded-xl p-4 hover:border-[var(--accent)] transition-colors"
            >
              <div className="flex items-start justify-between gap-4">
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <code className="text-sm font-semibold text-[var(--accent)]">
                      {tool.name}
                    </code>
                    {server && (
                      <span
                        className={`px-2 py-0.5 rounded-full text-xs ${
                          server.status === "healthy"
                            ? "bg-green-100 text-green-700"
                            : "bg-red-100 text-red-700"
                        }`}
                      >
                        {server.server}
                      </span>
                    )}
                  </div>
                  <p className="text-sm text-[var(--muted)]">{tool.description}</p>
                </div>
              </div>

              {/* Parameters */}
              {tool.parameters &&
                Object.keys(tool.parameters).length > 0 &&
                tool.parameters.properties && (
                  <div className="mt-3 pt-3 border-t border-[var(--border)]">
                    <p className="text-xs font-medium text-[var(--muted)] mb-2">Parameters</p>
                    <div className="flex flex-wrap gap-2">
                      {Object.entries(
                        tool.parameters.properties as Record<
                          string,
                          { type?: string; description?: string }
                        >
                      ).map(([name, schema]) => (
                        <span
                          key={name}
                          className="inline-flex items-center gap-1 px-2 py-1 bg-gray-100 rounded-md text-xs"
                          title={schema.description || ""}
                        >
                          <span className="font-mono font-medium">{name}</span>
                          {schema.type && (
                            <span className="text-[var(--muted)]">: {schema.type}</span>
                          )}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
            </div>
          );
        })}

        {tools.length === 0 && (
          <div className="text-center py-16 text-[var(--muted)]">
            <p className="text-lg mb-2">No tools discovered</p>
            <p className="text-sm">Start the MCP servers and backend to see available tools.</p>
          </div>
        )}
      </div>
    </div>
  );
}
