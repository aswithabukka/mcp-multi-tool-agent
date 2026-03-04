"use client";

import { useState, useRef, useEffect } from "react";
import ChatMessage from "@/components/ChatMessage";
import ToolCallIndicator from "@/components/ToolCallIndicator";
import { sendMessage, type PlanStep, type ToolResult } from "@/lib/api";

interface Message {
  role: "user" | "assistant";
  content: string;
  plan?: PlanStep[];
  toolResults?: ToolResult[];
}

const EXAMPLE_QUERIES = [
  "Prep me for my 2pm meeting with Sarah",
  "How many meetings did we have last month vs tasks completed?",
  "What unreplied emails do I have?",
  "What's on my calendar today?",
  "Show me active projects and their status",
];

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [activeTools, setActiveTools] = useState<
    { tool: string; status: "running" | "success" | "error"; latency_ms?: number }[]
  >([]);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, activeTools]);

  async function handleSubmit(query?: string) {
    const msg = query || input.trim();
    if (!msg || loading) return;
    setInput("");

    const userMessage: Message = { role: "user", content: msg };
    setMessages((prev) => [...prev, userMessage]);
    setLoading(true);
    setActiveTools([]);

    try {
      const res = await sendMessage(msg);

      // Show tool activity
      if (res.tool_results.length > 0) {
        setActiveTools(
          res.tool_results.map((r) => ({
            tool: r.tool,
            status: r.status === "success" ? "success" : "error",
            latency_ms: r.latency_ms,
          }))
        );
      }

      const assistantMessage: Message = {
        role: "assistant",
        content: res.response,
        plan: res.plan,
        toolResults: res.tool_results,
      };

      setTimeout(() => {
        setMessages((prev) => [...prev, assistantMessage]);
        setActiveTools([]);
        setLoading(false);
      }, 500);
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content:
            "Sorry, I encountered an error. Please make sure the backend is running (`make run` or `docker compose up`).",
        },
      ]);
      setActiveTools([]);
      setLoading(false);
    }
  }

  return (
    <div className="flex flex-col h-[calc(100vh-3.5rem)]">
      {/* Messages area */}
      <div className="flex-1 overflow-y-auto px-4 py-6 max-w-3xl mx-auto w-full">
        {messages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full text-center">
            <div className="w-16 h-16 rounded-2xl bg-[var(--accent)] flex items-center justify-center mb-4">
              <span className="text-white text-2xl font-bold">AD</span>
            </div>
            <h2 className="text-xl font-semibold mb-2">Welcome to AgentDesk</h2>
            <p className="text-[var(--muted)] mb-6 max-w-md">
              I connect to your Calendar, Email, Slack, and Database to help you
              with cross-tool productivity queries.
            </p>
            <div className="grid gap-2 w-full max-w-md">
              {EXAMPLE_QUERIES.map((q) => (
                <button
                  key={q}
                  onClick={() => handleSubmit(q)}
                  className="text-left px-4 py-3 rounded-xl border border-[var(--border)] bg-[var(--surface)] hover:border-[var(--accent)] hover:bg-blue-50 transition-all text-sm text-[var(--foreground)]"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <>
            {messages.map((msg, i) => (
              <ChatMessage
                key={i}
                role={msg.role}
                content={msg.content}
                plan={msg.plan}
                toolResults={msg.toolResults}
              />
            ))}
            {activeTools.length > 0 && <ToolCallIndicator tools={activeTools} />}
            {loading && activeTools.length === 0 && (
              <div className="flex justify-start mb-4">
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 rounded-full bg-gray-800 flex items-center justify-center">
                    <span className="text-white text-xs">AD</span>
                  </div>
                  <div className="bg-[var(--surface)] border border-[var(--border)] rounded-2xl px-4 py-3 flex gap-1">
                    <span className="typing-dot w-2 h-2 rounded-full bg-gray-400" />
                    <span className="typing-dot w-2 h-2 rounded-full bg-gray-400" />
                    <span className="typing-dot w-2 h-2 rounded-full bg-gray-400" />
                  </div>
                </div>
              </div>
            )}
          </>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input area */}
      <div className="border-t border-[var(--border)] bg-[var(--surface)] p-4">
        <div className="max-w-3xl mx-auto">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSubmit();
            }}
            className="flex gap-3"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about your calendar, emails, Slack, or data..."
              disabled={loading}
              className="flex-1 rounded-xl border border-[var(--border)] px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-[var(--accent)] focus:border-transparent disabled:opacity-50"
            />
            <button
              type="submit"
              disabled={loading || !input.trim()}
              className="px-6 py-3 rounded-xl bg-[var(--accent)] text-white text-sm font-medium hover:bg-brand-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              Send
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
