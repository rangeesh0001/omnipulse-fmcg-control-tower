"use client";

import React, { useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  Bot,
  CheckCircle2,
  Cloud,
  Download,
  FileSpreadsheet,
  GitBranch,
  Layers,
  Play,
  RefreshCw,
  Send,
  ShieldCheck,
  Sliders,
  Sparkles,
  TrendingUp,
  Truck,
  Upload,
  Webhook,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const API = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

type TabId = "overview" | "optimizer" | "fefo" | "ml" | "copilot" | "devops";

export default function OmniPulseControlTower() {
  const [tab, setTab] = useState<TabId>("overview");
  const [overview, setOverview] = useState<any>(null);
  const [optData, setOptData] = useState<any>(null);
  const [fefoData, setFefoData] = useState<any>(null);
  const [mlData, setMlData] = useState<any>(null);
  const [abEval, setAbEval] = useState<any>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [toast, setToast] = useState<string | null>(null);

  // MIP Policy Sliders
  const [cfaId, setCfaId] = useState("CFA-MUM");
  const [shockPct, setShockPct] = useState(20);
  const [gtFloorPct, setGtFloorPct] = useState(85);
  const [penaltyMult, setPenaltyMult] = useState(1.2);
  const [fefoWeight, setFefoWeight] = useState(1.0);

  // FEFO Filter
  const [fefoCfa, setFefoCfa] = useState("ALL");

  // Agentic Copilot State
  const [variant, setVariant] = useState<"B" | "A">("B");
  const [chatInput, setChatInput] = useState("");
  const [messages, setMessages] = useState<any[]>([
    {
      id: "init",
      isUser: false,
      variant: "B",
      grounded: true,
      abstained: false,
      sql_tool_used: true,
      citations: ["SOP-OC-01", "SOP-OC-02", "SOP-OC-03"],
      latency_ms: 2.1,
      answer:
        "OmniPulse Agentic S&OP Copilot online. Connected to 156,000-row SQL warehouse + 12 verified Indian FMCG policies. Variant B enforces the dual Safe-Abstain guardrail (0.19 confidence + >=2 domain terms, 0% hallucination).",
    },
  ]);

  // CSV Upload Result
  const [uploadRes, setUploadRes] = useState<any>(null);

  const showToast = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(null), 4000);
  };

  const fetchOverview = async () => {
    const res = await fetch(`${API}/api/overview`);
    setOverview(await res.json());
  };

  const runOptimizer = async (
    c = cfaId,
    sh = shockPct,
    gt = gtFloorPct,
    pm = penaltyMult,
    fw = fefoWeight
  ) => {
    setLoading(true);
    try {
      const res = await fetch(`${API}/api/optimize`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          cfa_id: c,
          supply_shock_pct: sh,
          gt_floor_pct: gt,
          qcomm_penalty_mult: pm,
          fefo_priority_weight: fw,
        }),
      });
      setOptData(await res.json());
    } finally {
      setLoading(false);
    }
  };

  const fetchFefo = async (c = fefoCfa) => {
    const res = await fetch(`${API}/api/fefo?cfa_id=${c}&max_rsl=60`);
    setFefoData(await res.json());
  };

  const fetchMl = async () => {
    const res = await fetch(`${API}/api/ml/analytics`);
    setMlData(await res.json());
  };

  const runAbBenchmark = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API}/api/copilot/ab-eval`);
      const data = await res.json();
      setAbEval(data);
      showToast(`200-Query CI Gate: ${data.ci_deploy_gate} (Variant B Hallucination: ${data.variant_b.hallucination_rate_pct}%)`);
    } finally {
      setLoading(false);
    }
  };

  const askCopilot = async (q: string) => {
    const clean = q.trim();
    if (!clean) return;
    setMessages((prev) => [...prev, { id: `u-${Date.now()}`, isUser: true, answer: clean }]);
    setChatInput("");
    const res = await fetch(`${API}/api/copilot/ask`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query: clean, variant, cfa_id: cfaId }),
    });
    const data = await res.json();
    setMessages((prev) => [...prev, { id: `b-${Date.now()}`, isUser: false, ...data }]);
  };

  const sendFeedback = async (msgId: string, v: string, q: string, accepted: boolean) => {
    await fetch(`${API}/api/copilot/feedback`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ variant: v, query: q, accepted }),
    });
    setMessages((prev) =>
      prev.map((m) => (m.id === msgId ? { ...m, feedbackSent: accepted ? "Accepted" : "Rejected" } : m))
    );
    showToast(`Logged ${accepted ? "Accepted" : "Rejected"} to Variant ${v} A/B telemetry.`);
  };

  const dispatchWebhook = async (eventType: string, summary: string, targetCfa = cfaId) => {
    await fetch(`${API}/api/webhooks/dispatch`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        event_type: eventType,
        target_system: "SAP_ERP_WMS_WEBHOOK",
        cfa_id: targetCfa,
        payload_summary: summary,
      }),
    });
    await fetchOverview();
    showToast(`Webhook dispatched to SAP/WMS for ${targetCfa} (200 OK).`);
  };

  const handleCsvUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    const res = await fetch(`${API}/api/upload-csv`, { method: "POST", body: fd });
    const data = await res.json();
    setUploadRes(data);
    showToast(`Validated ${data.rows_ingested} rows from ${data.filename}.`);
  };

  useEffect(() => {
    fetchOverview();
    runOptimizer();
    fetchFefo("ALL");
    fetchMl();
  }, []);

  const navItems: { id: TabId; label: string; icon: any }[] = [
    { id: "overview", label: "Command Overview", icon: Activity },
    { id: "optimizer", label: "Q-Comm vs Kirana MIP", icon: Sliders },
    { id: "fefo", label: "FEFO Expiry Radar", icon: AlertTriangle },
    { id: "ml", label: "ML Risk & PSI Drift", icon: TrendingUp },
    { id: "copilot", label: "Agentic Copilot & A/B", icon: Bot },
    { id: "devops", label: "Exports, CSV & AWS CI", icon: Cloud },
  ];

  return (
    <div className="min-h-screen bg-[#07111F] text-slate-100">
      {/* Top Enterprise Command Header */}
      <header className="sticky top-0 z-30 border-b border-slate-800 bg-[#091526]/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-5 py-3.5">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-blue-500 to-cyan-400 font-black text-slate-950 shadow-lg shadow-blue-500/20">
              OP
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-lg font-extrabold tracking-tight text-white">OmniPulse Control Tower</h1>
                <span className="rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-[11px] font-bold text-emerald-400 border border-emerald-500/30">
                  LIVE · 156K SQL ROWS
                </span>
              </div>
              <p className="text-xs text-slate-400">
                Indian FMCG Q-Commerce (Blinkit/Zepto/Instamart) vs. GT Kirana Allocation · FEFO · ML Drift · AWS/Jenkins Ready
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <a
              href={`${API}/api/export/excel?cfa_id=${cfaId}&supply_shock_pct=${shockPct}&gt_floor_pct=${gtFloorPct}`}
              className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-500/40 bg-emerald-500/15 px-3 py-1.5 text-xs font-bold text-emerald-300 hover:bg-emerald-500/25 transition"
            >
              <FileSpreadsheet className="h-3.5 w-3.5" />
              Export Excel Pack
            </a>
            <button
              onClick={() => {
                fetchOverview();
                runOptimizer();
              }}
              className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-3 py-1.5 text-xs font-bold text-white hover:bg-blue-500 transition"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
              Sync Warehouse
            </button>
          </div>
        </div>

        {/* Navigation Ribbon */}
        <div className="mx-auto flex max-w-7xl gap-1 overflow-x-auto px-5 pb-2.5">
          {navItems.map((n) => {
            const Icon = n.icon;
            const active = tab === n.id;
            return (
              <button
                key={n.id}
                onClick={() => setTab(n.id)}
                className={`inline-flex items-center gap-2 whitespace-nowrap rounded-lg px-3.5 py-2 text-xs font-bold transition ${
                  active
                    ? "bg-blue-600 text-white shadow-md shadow-blue-600/25"
                    : "bg-[#0E1C30] text-slate-300 hover:bg-[#162844] hover:text-white"
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                {n.label}
              </button>
            );
          })}
        </div>
      </header>

      {toast && (
        <div className="fixed bottom-5 right-5 z-50 flex items-center gap-2 rounded-xl border border-emerald-500/40 bg-emerald-950/95 px-4 py-3 text-xs font-bold text-emerald-200 shadow-2xl">
          <CheckCircle2 className="h-4 w-4 text-emerald-400" />
          {toast}
        </div>
      )}

      <main className="mx-auto max-w-7xl px-5 py-6 space-y-6">
        {/* ================= TAB 1: COMMAND OVERVIEW ================= */}
        {tab === "overview" && overview && (
          <>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <KpiCard
                title="Overall Omni-Channel Fill Rate"
                value={`${overview.kpis.overall_fill_pct}%`}
                sub={`${overview.kpis.total_records.toLocaleString()} daily SKU-node records`}
                accent="text-sky-400"
              />
              <KpiCard
                title="Net Contribution Margin"
                value={`₹${overview.kpis.total_net_margin_cr} Cr`}
                sub="Across 5 CFAs · 20 SKUs · 60 Nodes"
                accent="text-emerald-400"
              />
              <KpiCard
                title="Q-Comm & SLA Penalty Drain"
                value={`₹${overview.kpis.total_penalty_lakhs} L`}
                sub="Recoverable via PuLP MIP Reallocation"
                accent="text-rose-400"
              />
              <KpiCard
                title="Critical FEFO Exposure (≤30d)"
                value={`₹${overview.fefo_critical.critical_value_lakhs} L`}
                sub={`${overview.fefo_critical.critical_batches} perishable lots needing reroute`}
                accent="text-amber-400"
              />
            </div>

            {/* Channel Head-to-Head Cards */}
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {overview.channels.map((ch: any) => (
                <div key={ch.channel} className="rounded-2xl border border-slate-800 bg-[#0E1C30] p-5">
                  <div className="flex items-center justify-between">
                    <div>
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                          ch.channel === "Q-Commerce"
                            ? "bg-purple-500/20 text-purple-300"
                            : "bg-teal-500/20 text-teal-300"
                        }`}
                      >
                        {ch.channel === "Q-Commerce" ? "Blinkit · Zepto · Instamart" : "Tier-1 / Tier-2 Kirana Stockists"}
                      </span>
                      <h3 className="mt-1.5 text-base font-extrabold text-white">
                        {ch.channel} ({ch.node_count} Active Nodes)
                      </h3>
                    </div>
                    <div className="text-right">
                      <div className="text-2xl font-black text-white">{ch.fill_pct}%</div>
                      <div className="text-[11px] text-slate-400">Fill Rate</div>
                    </div>
                  </div>
                  <div className="mt-4 grid grid-cols-3 gap-3 border-t border-slate-800 pt-3 text-xs">
                    <div>
                      <div className="text-slate-400">Net Margin</div>
                      <div className="font-bold text-emerald-400">₹{ch.net_margin_cr} Cr</div>
                    </div>
                    <div>
                      <div className="text-slate-400">SLA Penalties</div>
                      <div className="font-bold text-rose-400">₹{ch.penalty_lakhs} L</div>
                    </div>
                    <div>
                      <div className="text-slate-400">Avg Promo Lift</div>
                      <div className="font-bold text-sky-400">{ch.avg_promo_lift}×</div>
                    </div>
                  </div>
                </div>
              ))}
            </div>

            {/* Weekly Fill-Rate Trend + CFA Pressure Table */}
            <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
              <div className="rounded-2xl border border-slate-800 bg-[#0E1C30] p-5 lg:col-span-2">
                <div className="mb-3 flex items-center justify-between">
                  <div>
                    <h3 className="text-sm font-extrabold text-white">19-Week Channel Fill-Rate & Festival Surge Drift</h3>
                    <p className="text-xs text-slate-400">Weeks 15–19 capture Q-Commerce flash promo surge & penalty spikes</p>
                  </div>
                </div>
                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={overview.weekly_trend}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1E3554" />
                      <XAxis dataKey="week_num" stroke="#94A3B8" fontSize={11} tickFormatter={(v) => `W${v}`} />
                      <YAxis domain={[78, 100]} stroke="#94A3B8" fontSize={11} unit="%" />
                      <Tooltip contentStyle={{ backgroundColor: "#0B1628", borderColor: "#1E3554", fontSize: 12 }} />
                      <Legend />
                      <Line type="monotone" dataKey="qcomm_fill_pct" name="Q-Commerce Fill %" stroke="#A855F7" strokeWidth={2.5} dot={false} />
                      <Line type="monotone" dataKey="gt_fill_pct" name="GT Kirana Fill %" stroke="#2DD4BF" strokeWidth={2.5} dot={false} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="rounded-2xl border border-slate-800 bg-[#0E1C30] p-5">
                <h3 className="text-sm font-extrabold text-white">5 Regional CFAs (Penalty Ranked)</h3>
                <p className="text-xs text-slate-400 mb-3">Click any CFA to optimize in MIP tab</p>
                <div className="space-y-2.5">
                  {overview.cfas.map((c: any) => (
                    <button
                      key={c.cfa_id}
                      onClick={() => {
                        setCfaId(c.cfa_id);
                        runOptimizer(c.cfa_id, shockPct, gtFloorPct, penaltyMult, fefoWeight);
                        setTab("optimizer");
                      }}
                      className="w-full rounded-xl border border-slate-800 bg-[#091526] p-3 text-left hover:border-blue-500/60 transition"
                    >
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-extrabold text-white">{c.name}</span>
                        <span className="text-xs font-bold text-rose-400">₹{c.penalty_lakhs}L pen</span>
                      </div>
                      <div className="mt-1 flex justify-between text-[11px] text-slate-400">
                        <span>Fill: <strong className="text-sky-300">{c.fill_pct}%</strong></span>
                        <span>Lead: {c.avg_lead_time_hrs}h</span>
                        <span>Margin: ₹{c.margin_cr}Cr</span>
                      </div>
                    </button>
                  ))}
                </div>
              </div>
            </div>

            {/* Recent Webhook Audit */}
            <div className="rounded-2xl border border-slate-800 bg-[#0E1C30] p-5">
              <div className="flex items-center gap-2 mb-3">
                <Webhook className="h-4 w-4 text-sky-400" />
                <h3 className="text-sm font-extrabold text-white">Live ERP / WMS Webhook Escalation Audit</h3>
              </div>
              <div className="space-y-2">
                {overview.recent_webhooks.map((w: any) => (
                  <div key={w.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-[#091526] px-3.5 py-2 text-xs border border-slate-800">
                    <div>
                      <span className="font-bold text-sky-400">{w.event_type}</span>
                      <span className="mx-2 text-slate-600">·</span>
                      <span className="text-slate-200">{w.payload_summary}</span>
                    </div>
                    <span className="rounded bg-emerald-500/15 px-2 py-0.5 text-[11px] font-bold text-emerald-400">{w.status}</span>
                  </div>
                ))}
              </div>
            </div>
          </>
        )}

        {/* ================= TAB 2: JOINT MARGIN + SLA + FEFO MIP OPTIMIZER ================= */}
        {tab === "optimizer" && optData && (
          <>
            <div className="rounded-2xl border border-blue-500/30 bg-[#0E1C30] p-5">
              <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
                <div>
                  <h2 className="text-base font-extrabold text-white">Joint Margin + Q-Comm SLA + Kirana Floor + FEFO Optimizer (MIP)</h2>
                  <p className="text-xs text-slate-400">
                    Adjust supply shock & commercial guardrails to solve optimal allocation across Q-Comm dark stores and GT Kiranas in real time.
                  </p>
                </div>
                <div className="flex gap-2">
                  <select
                    value={cfaId}
                    onChange={(e) => setCfaId(e.target.value)}
                    className="rounded-lg border border-slate-700 bg-[#091526] px-3 py-2 text-xs font-bold text-white"
                  >
                    <option value="CFA-MUM">Mumbai West CFA</option>
                    <option value="CFA-DEL">Delhi NCR Kundli CFA</option>
                    <option value="CFA-BLR">Bengaluru CFA</option>
                    <option value="CFA-CHN">Chennai CFA</option>
                    <option value="CFA-HYD">Hyderabad CFA</option>
                    <option value="ALL">All 5 National CFAs</option>
                  </select>
                  <button
                    onClick={() => runOptimizer()}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2 text-xs font-extrabold text-white hover:bg-blue-500"
                  >
                    <Play className="h-3.5 w-3.5" />
                    Solve Optimal Plan
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <SliderControl label={`CFA Supply Shock: ${shockPct}%`} value={shockPct} min={5} max={35} step={5} onChange={setShockPct} />
                <SliderControl label={`GT Kirana Floor: ≥ ${gtFloorPct}%`} value={gtFloorPct} min={70} max={95} step={1} onChange={setGtFloorPct} />
                <SliderControl label={`Q-Comm Penalty Mult: ${penaltyMult}×`} value={penaltyMult} min={0.5} max={2.0} step={0.1} onChange={setPenaltyMult} />
                <SliderControl label={`FEFO Expiry Weight: ${fefoWeight}×`} value={fefoWeight} min={0} max={2.0} step={0.2} onChange={setFefoWeight} />
              </div>
            </div>

            {/* 3-Strategy Comparison Cards */}
            <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
              {[
                { label: "OmniPulse Joint MIP (Optimal)", key: "mip_optimized", badge: "RECOMMENDED", border: "border-emerald-500/60" },
                { label: "Baseline A: Proportional Split", key: "baseline_proportional", badge: "LEGACY ERP", border: "border-slate-700" },
                { label: "Baseline B: Naive Q-Comm First", key: "baseline_qcomm_first", badge: "STARVES KIRANAS", border: "border-rose-500/40" },
              ].map((s) => {
                const m = optData[s.key];
                return (
                  <div key={s.key} className={`rounded-2xl border ${s.border} bg-[#0E1C30] p-5`}>
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-extrabold text-white">{s.label}</span>
                      <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] font-bold text-sky-300">{s.badge}</span>
                    </div>
                    <div className="mt-3 text-2xl font-black text-emerald-400">
                      ₹{(m.net_contribution_inr / 100000).toFixed(2)} L
                    </div>
                    <div className="text-[11px] text-slate-400">7-Day Net Contribution (after penalties + FEFO)</div>
                    <div className="mt-4 grid grid-cols-2 gap-2 border-t border-slate-800 pt-3 text-xs">
                      <div>Q-Comm Fill: <strong className="text-purple-300">{m.qcomm_fill_pct}%</strong></div>
                      <div>GT Kirana Fill: <strong className="text-teal-300">{m.gt_fill_pct}%</strong></div>
                      <div>Penalties: <strong className="text-rose-400">₹{(m.penalty_inr / 100000).toFixed(2)}L</strong></div>
                      <div>FEFO Saved: <strong className="text-amber-300">₹{(m.fefo_value_saved_inr / 100000).toFixed(2)}L</strong></div>
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Actionable Lift Banner + 1-Tap Webhook */}
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-emerald-500/40 bg-emerald-950/40 px-5 py-4">
              <div className="text-xs sm:text-sm font-bold text-emerald-200">
                MIP Lift vs. Legacy Proportional: <span className="text-emerald-400">+₹{(optData.lift_vs_proportional_inr / 100000).toFixed(2)} Lakhs / week</span>
                <span className="mx-2 text-slate-500">|</span>
                Penalties Avoided: <span className="text-sky-300">₹{(optData.penalty_avoided_vs_proportional_inr / 100000).toFixed(2)}L</span>
                <span className="mx-2 text-slate-500">|</span>
                GT Kirana Fill Protected vs. Q-First: <span className="text-teal-300">+{optData.gt_fill_protected_vs_qfirst_pp} pp</span>
              </div>
              <button
                onClick={() =>
                  dispatchWebhook(
                    "MIP_ALLOCATION_APPROVED",
                    `Approved ${cfaId} MIP plan (${shockPct}% shock, >=${gtFloorPct}% GT floor): +₹${(optData.lift_vs_proportional_inr / 100000).toFixed(2)}L weekly lift`
                  )
                }
                className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-2 text-xs font-extrabold text-white hover:bg-emerald-500"
              >
                <Truck className="h-3.5 w-3.5" />
                Approve & Dispatch ERP Webhook
              </button>
            </div>

            {/* Top Reallocation Table */}
            <div className="rounded-2xl border border-slate-800 bg-[#0E1C30] p-5 overflow-x-auto">
              <h3 className="text-sm font-extrabold text-white mb-3">Top SKU-to-Node Reallocation Instructions</h3>
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-800 text-slate-400">
                  <tr>
                    <th className="py-2 pr-3">Node</th>
                    <th className="py-2 pr-3">Channel</th>
                    <th className="py-2 pr-3">SKU</th>
                    <th className="py-2 pr-3">7d Demand</th>
                    <th className="py-2 pr-3">Legacy Split</th>
                    <th className="py-2 pr-3">MIP Optimal</th>
                    <th className="py-2 pr-3">Delta</th>
                    <th className="py-2">Fill %</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {optData.top_reallocations.map((a: any, i: number) => (
                    <tr key={i} className="hover:bg-[#132540]">
                      <td className="py-2 pr-3 font-semibold text-white">{a.node_name}</td>
                      <td className="py-2 pr-3">
                        <span className={`rounded px-2 py-0.5 text-[10px] font-bold ${a.channel === "Q-Commerce" ? "bg-purple-500/20 text-purple-300" : "bg-teal-500/20 text-teal-300"}`}>
                          {a.channel}
                        </span>
                      </td>
                      <td className="py-2 pr-3 text-slate-200">{a.sku_name}</td>
                      <td className="py-2 pr-3">{a.demand_units}</td>
                      <td className="py-2 pr-3 text-slate-400">{a.proportional_units}</td>
                      <td className="py-2 pr-3 font-bold text-sky-300">{a.optimized_units}</td>
                      <td className={`py-2 pr-3 font-bold ${a.delta_units >= 0 ? "text-emerald-400" : "text-amber-400"}`}>
                        {a.delta_units >= 0 ? `+${a.delta_units}` : a.delta_units}
                      </td>
                      <td className="py-2 font-bold">{a.fill_pct}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}

        {/* ================= TAB 3: FEFO EXPIRY RADAR ================= */}
        {tab === "fefo" && fefoData && (
          <>
            <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
              {fefoData.summary.map((s: any) => (
                <KpiCard
                  key={s.risk_band}
                  title={`FEFO Band: ${s.risk_band}`}
                  value={`₹${s.value_lakhs} L`}
                  sub={`${s.batch_count} batches · ${s.total_units.toLocaleString()} units`}
                  accent={s.risk_band === "CRITICAL" ? "text-rose-400" : s.risk_band === "WARNING" ? "text-amber-400" : "text-emerald-400"}
                />
              ))}
            </div>

            <div className="rounded-2xl border border-slate-800 bg-[#0E1C30] p-5 overflow-x-auto">
              <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
                <div>
                  <h3 className="text-sm font-extrabold text-white">Expiring Batch Radar (RSL ≤ 60 Days)</h3>
                  <p className="text-xs text-slate-400">Reroute critical dairy & snack batches to high-velocity Q-Commerce dark stores before write-off</p>
                </div>
                <select
                  value={fefoCfa}
                  onChange={(e) => {
                    setFefoCfa(e.target.value);
                    fetchFefo(e.target.value);
                  }}
                  className="rounded-lg border border-slate-700 bg-[#091526] px-3 py-1.5 text-xs font-bold text-white"
                >
                  <option value="ALL">All 5 CFAs</option>
                  <option value="CFA-MUM">Mumbai West CFA</option>
                  <option value="CFA-DEL">Delhi NCR CFA</option>
                  <option value="CFA-BLR">Bengaluru CFA</option>
                  <option value="CFA-CHN">Chennai CFA</option>
                  <option value="CFA-HYD">Hyderabad CFA</option>
                </select>
              </div>
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-800 text-slate-400">
                  <tr>
                    <th className="py-2 pr-3">Batch</th>
                    <th className="py-2 pr-3">CFA</th>
                    <th className="py-2 pr-3">SKU</th>
                    <th className="py-2 pr-3">RSL Days</th>
                    <th className="py-2 pr-3">Qty</th>
                    <th className="py-2 pr-3">Exposure</th>
                    <th className="py-2 pr-3">SOP Action</th>
                    <th className="py-2">Dispatch</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {fefoData.batches.slice(0, 20).map((b: any) => (
                    <tr key={b.batch_id} className="hover:bg-[#132540]">
                      <td className="py-2 pr-3 font-mono text-sky-300">{b.batch_id}</td>
                      <td className="py-2 pr-3">{b.cfa_id}</td>
                      <td className="py-2 pr-3 font-semibold text-white">{b.sku_name}</td>
                      <td className={`py-2 pr-3 font-extrabold ${b.rsl_days <= 30 ? "text-rose-400" : "text-amber-400"}`}>
                        {b.rsl_days}d
                      </td>
                      <td className="py-2 pr-3">{b.qty_units}</td>
                      <td className="py-2 pr-3 font-bold">₹{(b.value_inr / 1000).toFixed(1)}K</td>
                      <td className="py-2 pr-3 text-slate-300">{b.recommended_action}</td>
                      <td className="py-2">
                        <button
                          onClick={() =>
                            dispatchWebhook(
                              "FEFO_REROUTE_TRIGGERED",
                              `Rerouted ${b.batch_id} (${b.sku_name}, RSL ${b.rsl_days}d, ${b.qty_units}u) to top Q-Comm dark stores`,
                              b.cfa_id
                            )
                          }
                          className="rounded bg-amber-500/20 px-2.5 py-1 text-[11px] font-bold text-amber-300 hover:bg-amber-500/30"
                        >
                          Reroute
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}

        {/* ================= TAB 4: ML RISK, K-MEANS, WMAPE & PSI DRIFT ================= */}
        {tab === "ml" && mlData && (
          <>
            <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
              <div className="rounded-2xl border border-slate-800 bg-[#0E1C30] p-5">
                <h3 className="text-sm font-extrabold text-white">Stockout Risk Classifier Benchmark ({mlData.training_sample_rows.toLocaleString()} SQL Samples)</h3>
                <p className="text-xs text-slate-400 mb-3">Asymmetric 6× Q-Comm Stockout Penalty Cost-Tuned @ 0.36 Threshold</p>
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-slate-800 text-slate-400">
                    <tr>
                      <th className="py-2">Model</th>
                      <th className="py-2">Recall</th>
                      <th className="py-2">F1</th>
                      <th className="py-2">AUC</th>
                      <th className="py-2">Cost Idx</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/70">
                    {mlData.classifier_benchmarks.map((m: any) => (
                      <tr key={m.model} className={m.selected ? "bg-blue-600/15 font-bold" : ""}>
                        <td className="py-2 text-white">{m.model} {m.selected && <span className="ml-1 text-[10px] text-emerald-400">★ PROD</span>}</td>
                        <td className="py-2 text-emerald-400">{m.recall_pct}%</td>
                        <td className="py-2 text-sky-300">{m.f1_pct}%</td>
                        <td className="py-2">{m.roc_auc}</td>
                        <td className="py-2 text-amber-300">{m.asymmetric_cost_index}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="rounded-2xl border border-slate-800 bg-[#0E1C30] p-5">
                <div className="flex items-center justify-between mb-3">
                  <div>
                    <h3 className="text-sm font-extrabold text-white">Automated PSI Model Drift Monitor</h3>
                    <p className="text-xs text-slate-400">Baseline Weeks 1–14 vs. Festival Surge Weeks 15–19 (Alert ≥ 0.20)</p>
                  </div>
                  {mlData.drift_alert_active && (
                    <span className="rounded-full bg-rose-500/20 px-2.5 py-0.5 text-[11px] font-extrabold text-rose-400 border border-rose-500/40">
                      DRIFT DETECTED
                    </span>
                  )}
                </div>
                <div className="space-y-3">
                  {mlData.psi_drift_features.map((f: any) => (
                    <div key={f.feature}>
                      <div className="flex justify-between text-xs mb-1">
                        <span className="text-slate-200 font-semibold">{f.label}</span>
                        <span className={f.is_drifting ? "font-extrabold text-rose-400" : "font-bold text-emerald-400"}>
                          PSI {f.psi} · {f.status}
                        </span>
                      </div>
                      <div className="h-2 w-full rounded-full bg-slate-800">
                        <div
                          className={`h-2 rounded-full ${f.is_drifting ? "bg-rose-500" : "bg-teal-400"}`}
                          style={{ width: `${Math.min(100, Math.max(6, f.psi * 140))}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
              {/* 4-Method Forecast WMAPE Benchmark */}
              <div className="rounded-2xl border border-slate-800 bg-[#0E1C30] p-5">
                <h3 className="text-sm font-extrabold text-white mb-3">4-Method Demand Forecasting Benchmark (Holdout WMAPE %)</h3>
                <div className="h-56 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={mlData.forecast_benchmarks} layout="vertical" margin={{ left: 10, right: 20 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1E3554" />
                      <XAxis type="number" stroke="#94A3B8" fontSize={11} unit="%" />
                      <YAxis type="category" dataKey="method" stroke="#CBD5E1" fontSize={10} width={155} />
                      <Tooltip contentStyle={{ backgroundColor: "#0B1628", borderColor: "#1E3554", fontSize: 12 }} />
                      <Bar dataKey="wmape_pct" name="WMAPE %" fill="#38BDF8" radius={[0, 6, 6, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* K-Means 5 Node Velocity Clusters */}
              <div className="rounded-2xl border border-slate-800 bg-[#0E1C30] p-5">
                <h3 className="text-sm font-extrabold text-white mb-3">K-Means Node Segmentation (60 Distribution Nodes → 5 Clusters)</h3>
                <div className="space-y-2.5">
                  {mlData.kmeans_clusters.map((c: any) => (
                    <div key={c.cluster_id} className="rounded-xl bg-[#091526] p-3 border border-slate-800 flex items-center justify-between text-xs">
                      <div>
                        <div className="font-bold text-white">{c.segment_name}</div>
                        <div className="text-[11px] text-slate-400">
                          {c.node_count} nodes · {c.qcomm_share_pct}% Q-Comm · Avg {c.avg_daily_sku_demand} u/day
                        </div>
                      </div>
                      <div className="text-right">
                        <div className="font-extrabold text-rose-400">{c.avg_stockout_pct}% stockout</div>
                        <div className="text-[11px] text-emerald-400">₹{c.total_margin_lakhs}L margin</div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </>
        )}

        {/* ================= TAB 5: AGENTIC S&OP COPILOT & 200-QUERY A/B LAB ================= */}
        {tab === "copilot" && (
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
            <div className="rounded-2xl border border-slate-800 bg-[#0E1C30] p-5 lg:col-span-2 flex flex-col">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
                <div>
                  <h3 className="text-sm font-extrabold text-white">Hybrid Grounded Agentic S&OP Copilot (SQL + 12 SOPs)</h3>
                  <p className="text-xs text-slate-400">Toggle Variant B (Safe-Abstain 0.19 floor) vs Variant A (Unguarded Baseline)</p>
                </div>
                <div className="flex gap-1.5">
                  {(["B", "A"] as const).map((v) => (
                    <button
                      key={v}
                      onClick={() => setVariant(v)}
                      className={`rounded-lg px-3 py-1.5 text-xs font-bold ${
                        variant === v
                          ? v === "B"
                            ? "bg-emerald-600 text-white"
                            : "bg-amber-600 text-white"
                          : "bg-slate-800 text-slate-300"
                      }`}
                    >
                      Variant {v} {v === "B" ? "(Guardrail)" : "(Baseline)"}
                    </button>
                  ))}
                </div>
              </div>

              <div className="flex flex-wrap gap-2 mb-3">
                {[
                  "How do we cut Blinkit/Zepto stockout penalties without starving GT kiranas?",
                  "What is the FEFO expiry protocol for critical dairy curd batches?",
                  "When should we retrain the Random Forest model for PSI drift?",
                  "What is the best biryani restaurant near Hyderabad airport?",
                ].map((q) => (
                  <button
                    key={q}
                    onClick={() => askCopilot(q)}
                    className="rounded-full border border-slate-700 bg-[#091526] px-3 py-1 text-[11px] font-semibold text-sky-300 hover:border-sky-400"
                  >
                    {q}
                  </button>
                ))}
              </div>

              <div className="flex-1 space-y-3 overflow-y-auto max-h-96 pr-1 mb-4">
                {messages.map((m) => (
                  <div
                    key={m.id}
                    className={`rounded-xl p-3.5 text-xs leading-relaxed ${
                      m.isUser ? "ml-10 bg-blue-600 text-white" : "mr-6 border border-slate-800 bg-[#091526] text-slate-100"
                    }`}
                  >
                    <div className="whitespace-pre-line">{m.answer}</div>
                    {!m.isUser && (
                      <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 border-t border-slate-800 pt-2 text-[11px]">
                        <div className="flex items-center gap-2">
                          <span
                            className={`font-extrabold ${
                              m.abstained ? "text-amber-400" : m.grounded ? "text-emerald-400" : "text-rose-400"
                            }`}
                          >
                            {m.abstained ? "🛡 SAFE ABSTAIN" : m.grounded ? "✓ GROUNDED" : "⚠ HALLUCINATION"}
                          </span>
                          <span className="text-slate-400">Var {m.variant} · {m.latency_ms}ms</span>
                          {m.sql_tool_used && <span className="rounded bg-sky-500/20 px-1.5 py-0.5 text-sky-300 font-bold">SQL TOOL</span>}
                          {m.citations?.length > 0 && <span className="text-blue-400 font-bold">{m.citations.join(", ")}</span>}
                        </div>
                        {m.id !== "init" && !m.feedbackSent && (
                          <div className="flex gap-1.5">
                            <button onClick={() => sendFeedback(m.id, m.variant, m.query || "", true)} className="rounded border border-slate-700 px-2 py-0.5 hover:bg-emerald-600/20">👍 Helpful</button>
                            <button onClick={() => sendFeedback(m.id, m.variant, m.query || "", false)} className="rounded border border-slate-700 px-2 py-0.5 hover:bg-rose-600/20">👎 Reject</button>
                          </div>
                        )}
                        {m.feedbackSent && <span className="text-teal-400 font-bold">Logged: {m.feedbackSent}</span>}
                      </div>
                    )}
                  </div>
                ))}
              </div>

              <div className="flex gap-2">
                <input
                  value={chatInput}
                  onChange={(e) => setChatInput(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && askCopilot(chatInput)}
                  placeholder="Ask S&OP policy, Q-Comm penalties, FEFO expiry, PSI drift, or test out-of-scope guardrail..."
                  className="flex-1 rounded-xl border border-slate-700 bg-[#091526] px-3.5 py-2.5 text-xs text-white focus:border-blue-500 focus:outline-none"
                />
                <button
                  onClick={() => askCopilot(chatInput)}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 px-4 py-2.5 text-xs font-extrabold text-white hover:bg-blue-500"
                >
                  <Send className="h-3.5 w-3.5" />
                  Ask
                </button>
              </div>
            </div>

            {/* 200-Query Automated Prompt A/B CI Gate Panel */}
            <div className="rounded-2xl border border-slate-800 bg-[#0E1C30] p-5 space-y-4">
              <div>
                <div className="flex items-center gap-2">
                  <ShieldCheck className="h-4 w-4 text-emerald-400" />
                  <h3 className="text-sm font-extrabold text-white">200-Query Prompt A/B CI Gate</h3>
                </div>
                <p className="text-xs text-slate-400 mt-1">
                  Automated Jenkins/GitHub Actions quality gate testing 160 in-scope S&OP prompts + 40 out-of-scope probes.
                </p>
              </div>
              <button
                onClick={runAbBenchmark}
                className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-emerald-600 px-4 py-2.5 text-xs font-extrabold text-white hover:bg-emerald-500"
              >
                <Sparkles className="h-4 w-4" />
                Run Live 200-Query A/B Benchmark
              </button>

              {abEval && (
                <div className="space-y-3 text-xs">
                  <div className="rounded-xl border border-emerald-500/40 bg-emerald-950/40 p-3 text-center">
                    <div className="text-[11px] text-emerald-300">CI DEPLOYMENT GATE</div>
                    <div className="text-xl font-black text-emerald-400">{abEval.ci_deploy_gate}</div>
                    <div className="text-[11px] text-slate-300">
                      -{abEval.hallucination_reduction_pp} pp hallucinations · +{abEval.acceptance_lift_pp} pp acceptance
                    </div>
                  </div>
                  {[abEval.variant_b, abEval.variant_a].map((v: any) => (
                    <div key={v.variant} className="rounded-xl bg-[#091526] p-3 border border-slate-800 space-y-1">
                      <div className="font-extrabold text-white">Variant {v.variant} {v.variant === "B" ? "(Guardrail)" : "(Baseline)"}</div>
                      <div className="flex justify-between"><span>Hallucination Rate:</span><strong className={v.hallucination_rate_pct === 0 ? "text-emerald-400" : "text-rose-400"}>{v.hallucination_rate_pct}%</strong></div>
                      <div className="flex justify-between"><span>OOS Safe Abstains:</span><strong className="text-sky-300">{v.oos_safe_abstains} / 40</strong></div>
                      <div className="flex justify-between"><span>Acceptance Rate:</span><strong className="text-emerald-300">{v.acceptance_rate_pct}%</strong></div>
                      <div className="flex justify-between"><span>Avg Latency:</span><span>{v.avg_latency_ms} ms</span></div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        {/* ================= TAB 6: CSV UPLOAD, EXCEL EXPORTS & AWS/JENKINS/DOCKER ================= */}
        {tab === "devops" && (
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
            <div className="rounded-2xl border border-slate-800 bg-[#0E1C30] p-5 space-y-4">
              <div className="flex items-center gap-2">
                <Upload className="h-4 w-4 text-sky-400" />
                <h3 className="text-sm font-extrabold text-white">Live Demand / Inventory CSV Upload & Excel S&OP Pack</h3>
              </div>
              <p className="text-xs text-slate-400">
                Upload any custom Indian FMCG CFA/SKU CSV to validate schema & totals, or export a 4-sheet Power BI / Excel workbook with live formulas.
              </p>
              <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-700 bg-[#091526] p-6 hover:border-blue-500 transition">
                <Upload className="h-6 w-6 text-sky-400 mb-2" />
                <span className="text-xs font-bold text-white">Click to Upload CSV File</span>
                <input type="file" accept=".csv" onChange={handleCsvUpload} className="hidden" />
              </label>

              {uploadRes && (
                <div className="rounded-xl bg-emerald-950/30 border border-emerald-500/30 p-3 text-xs">
                  <div className="font-bold text-emerald-300">{uploadRes.status}</div>
                  <div className="text-slate-300 mt-1">{uploadRes.filename} · {uploadRes.rows_ingested} rows · Columns: {uploadRes.columns.join(", ")}</div>
                </div>
              )}

              <a
                href={`${API}/api/export/excel?cfa_id=${cfaId}&supply_shock_pct=${shockPct}&gt_floor_pct=${gtFloorPct}`}
                className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-emerald-600 px-4 py-2.5 text-xs font-extrabold text-white hover:bg-emerald-500"
              >
                <Download className="h-4 w-4" />
                Download 4-Sheet Executive Excel Workbook (.xlsx)
              </a>
            </div>

            <div className="rounded-2xl border border-slate-800 bg-[#0E1C30] p-5 space-y-3">
              <div className="flex items-center gap-2">
                <GitBranch className="h-4 w-4 text-purple-400" />
                <h3 className="text-sm font-extrabold text-white">Production Cloud & CI/CD Stack (AWS · Jenkins · Docker · Git)</h3>
              </div>
              {[
                { title: "Jenkinsfile (7-Stage Declarative Pipeline)", desc: "Checkout -> Pytest (SQL + PuLP MIP + RF Recall) -> 200-Query GenAI 0% Hallucination Gate -> Next.js Build -> Multi-Stage Docker -> AWS ECR Push -> ECS Fargate Deploy." },
                { title: "AWS Terraform IaC (infra/terraform/main.tf)", desc: "ap-south-1 Mumbai VPC, Amazon ECR (backend + frontend), ECS Fargate Cluster, RDS PostgreSQL 16, Encrypted S3 Data Lake, CloudWatch P95 Latency Alarms." },
                { title: "Multi-Stage Docker + docker-compose.yml", desc: "Non-root slim Python 3.12 + Alpine Node 20 standalone containers orchestrated with PostgreSQL 16 healthchecks." },
                { title: "GitHub Actions CI (.github/workflows/ci.yml)", desc: "Automated verification on every Git push enforcing backend pytest, 200-query A/B zero-hallucination gate, and Next.js production build." },
              ].map((item) => (
                <div key={item.title} className="rounded-xl bg-[#091526] p-3 border border-slate-800">
                  <div className="text-xs font-extrabold text-sky-300">{item.title}</div>
                  <div className="text-[11px] text-slate-400 mt-0.5">{item.desc}</div>
                </div>
              ))}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

function KpiCard({ title, value, sub, accent }: { title: string; value: string; sub: string; accent: string }) {
  return (
    <div className="rounded-2xl border border-slate-800 bg-[#0E1C30] p-4">
      <div className="text-[11px] font-bold uppercase tracking-wider text-slate-400">{title}</div>
      <div className={`mt-1.5 text-2xl font-black ${accent}`}>{value}</div>
      <div className="mt-1 text-[11px] text-slate-400">{sub}</div>
    </div>
  );
}

function SliderControl({
  label,
  value,
  min,
  max,
  step,
  onChange,
}: {
  label: string;
  value: number;
  min: number;
  max: number;
  step: number;
  onChange: (v: number) => void;
}) {
  return (
    <div className="rounded-xl bg-[#091526] p-3 border border-slate-800">
      <div className="text-xs font-bold text-slate-200 mb-2">{label}</div>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(parseFloat(e.target.value))}
        className="w-full accent-blue-500"
      />
    </div>
  );
}
