import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "AgentDesk — AI Productivity Agent",
  description: "MCP-Native Multi-Tool Productivity Agent",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-[var(--background)]">
        <nav className="border-b border-[var(--border)] bg-[var(--surface)] sticky top-0 z-50">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="flex items-center justify-between h-14">
              <div className="flex items-center gap-2">
                <div className="w-8 h-8 rounded-lg bg-[var(--accent)] flex items-center justify-center">
                  <span className="text-white font-bold text-sm">AD</span>
                </div>
                <span className="font-semibold text-lg">AgentDesk</span>
              </div>
              <div className="flex gap-6 text-sm">
                <a href="/" className="text-[var(--foreground)] hover:text-[var(--accent)] transition-colors">Chat</a>
                <a href="/tools" className="text-[var(--muted)] hover:text-[var(--accent)] transition-colors">Tools</a>
                <a href="/dashboard" className="text-[var(--muted)] hover:text-[var(--accent)] transition-colors">Dashboard</a>
              </div>
            </div>
          </div>
        </nav>
        <main>{children}</main>
      </body>
    </html>
  );
}
