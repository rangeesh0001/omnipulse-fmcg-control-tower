import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "OmniPulse Control Tower — Q-Commerce vs. Kirana Allocation & AI S&OP",
  description:
    "Enterprise Indian FMCG Omni-Channel Supply Chain Control Tower with PuLP MIP Optimizer, FEFO Expiry Radar, Cost-Tuned ML Drift & Grounded Agentic S&OP Copilot",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
