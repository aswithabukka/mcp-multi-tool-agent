"use client";

interface ChatMessageProps {
  role: "user" | "assistant";
  content: string;
  plan?: { step: number; tool: string; description: string }[];
  toolResults?: { tool: string; status: string; latency_ms: number }[];
}

export default function ChatMessage({ role, content, plan, toolResults }: ChatMessageProps) {
  const isUser = role === "user";

  return (
    <div className={`animate-fade-in flex ${isUser ? "justify-end" : "justify-start"} mb-4`}>
      <div className={`max-w-[75%] ${isUser ? "order-2" : ""}`}>
        {/* Avatar */}
        <div className={`flex items-start gap-3 ${isUser ? "flex-row-reverse" : ""}`}>
          <div
            className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 ${
              isUser ? "bg-brand-600" : "bg-gray-800"
            }`}
          >
            <span className="text-white text-xs font-medium">
              {isUser ? "You" : "AD"}
            </span>
          </div>

          <div className="flex flex-col gap-2">
            {/* Plan display */}
            {plan && plan.length > 0 && (
              <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 text-sm">
                <p className="font-medium text-blue-800 mb-2">Execution Plan</p>
                {plan.map((step) => (
                  <div key={step.step} className="flex items-center gap-2 mb-1 text-blue-700">
                    <span className="w-5 h-5 rounded-full bg-blue-200 text-blue-800 text-xs flex items-center justify-center shrink-0">
                      {step.step}
                    </span>
                    <span className="font-mono text-xs">{step.tool}</span>
                    <span className="text-blue-500">—</span>
                    <span>{step.description}</span>
                  </div>
                ))}
              </div>
            )}

            {/* Tool results */}
            {toolResults && toolResults.length > 0 && (
              <div className="flex flex-wrap gap-2">
                {toolResults.map((r, i) => (
                  <span
                    key={i}
                    className={`inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium ${
                      r.status === "success"
                        ? "bg-green-100 text-green-700"
                        : "bg-red-100 text-red-700"
                    }`}
                  >
                    <span
                      className={`w-1.5 h-1.5 rounded-full ${
                        r.status === "success" ? "bg-green-500" : "bg-red-500"
                      }`}
                    />
                    {r.tool} ({r.latency_ms}ms)
                  </span>
                ))}
              </div>
            )}

            {/* Message content */}
            <div
              className={`rounded-2xl px-4 py-3 ${
                isUser
                  ? "bg-brand-600 text-white"
                  : "bg-[var(--surface)] border border-[var(--border)] text-[var(--foreground)]"
              }`}
            >
              <div className="whitespace-pre-wrap text-sm leading-relaxed">
                {content}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
