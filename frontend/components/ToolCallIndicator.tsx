"use client";

interface ToolCallIndicatorProps {
  tools: { tool: string; status: "running" | "success" | "error"; latency_ms?: number }[];
}

export default function ToolCallIndicator({ tools }: ToolCallIndicatorProps) {
  if (tools.length === 0) return null;

  return (
    <div className="animate-fade-in flex justify-start mb-4">
      <div className="flex items-start gap-3">
        <div className="w-8 h-8 rounded-full bg-gray-800 flex items-center justify-center shrink-0">
          <span className="text-white text-xs font-medium">AD</span>
        </div>
        <div className="bg-[var(--surface)] border border-[var(--border)] rounded-2xl px-4 py-3">
          <p className="text-xs text-[var(--muted)] mb-2 font-medium">Calling tools...</p>
          <div className="flex flex-col gap-1.5">
            {tools.map((t, i) => (
              <div key={i} className="flex items-center gap-2 text-sm">
                {t.status === "running" ? (
                  <span className="relative flex h-2.5 w-2.5">
                    <span className="pulse-ring absolute inline-flex h-full w-full rounded-full bg-blue-400 opacity-75" />
                    <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-blue-500" />
                  </span>
                ) : t.status === "success" ? (
                  <span className="w-2.5 h-2.5 rounded-full bg-green-500" />
                ) : (
                  <span className="w-2.5 h-2.5 rounded-full bg-red-500" />
                )}
                <span className="font-mono text-xs text-[var(--foreground)]">{t.tool}</span>
                {t.latency_ms !== undefined && (
                  <span className="text-xs text-[var(--muted)]">{t.latency_ms}ms</span>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
