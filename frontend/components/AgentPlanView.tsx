"use client";

interface PlanStep {
  step: number;
  tool: string;
  params: Record<string, unknown>;
  depends_on: number[];
  description: string;
}

interface AgentPlanViewProps {
  plan: PlanStep[];
  completedSteps: Set<number>;
}

export default function AgentPlanView({ plan, completedSteps }: AgentPlanViewProps) {
  if (plan.length === 0) return null;

  return (
    <div className="bg-gray-50 border border-gray-200 rounded-xl p-4 mb-4 animate-fade-in">
      <h3 className="text-sm font-semibold text-gray-700 mb-3">Agent Plan</h3>
      <div className="space-y-2">
        {plan.map((step) => {
          const done = completedSteps.has(step.step);
          const isSynth = step.tool === "synthesize";
          return (
            <div
              key={step.step}
              className={`flex items-center gap-3 py-1.5 px-3 rounded-lg transition-colors ${
                done
                  ? "bg-green-50 border border-green-200"
                  : "bg-white border border-gray-100"
              }`}
            >
              <span
                className={`w-6 h-6 rounded-full text-xs flex items-center justify-center font-medium shrink-0 ${
                  done
                    ? "bg-green-500 text-white"
                    : "bg-gray-200 text-gray-600"
                }`}
              >
                {done ? "\u2713" : step.step}
              </span>
              <div className="flex-1 min-w-0">
                <span className="text-sm text-gray-800">{step.description}</span>
                {!isSynth && (
                  <span className="ml-2 font-mono text-xs text-gray-400">{step.tool}</span>
                )}
              </div>
              {step.depends_on.length > 0 && (
                <span className="text-xs text-gray-400 shrink-0">
                  after {step.depends_on.join(", ")}
                </span>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
