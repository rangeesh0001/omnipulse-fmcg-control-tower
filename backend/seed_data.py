"""
Benchmark-Calibrated Indian FMCG Multi-Echelon SQL Warehouse Seeder.
Creates 5 Metro/Tier-1 CFAs, 20 Indian FMCG SKUs, 60 Distribution Nodes
(25 Q-Commerce Dark Stores across Blinkit/Zepto/Instamart + 35 GT Kirana Distributors),
156,000 daily demand & fill-rate records (130 days x 60 nodes x 20 SKUs),
450 active FEFO batch lots, and 12 verified Indian FMCG S&OP policies.
"""
import os
import sqlite3
from datetime import date, timedelta
import numpy as np

DB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
DB_PATH = os.path.join(DB_DIR, "omnipulse.db")

CFAS = [
    ("CFA-MUM", "Mumbai West CFA", "Maharashtra", "West", 420000, 18.5),
    ("CFA-DEL", "Delhi NCR Kundli CFA", "Delhi NCR", "North", 460000, 21.0),
    ("CFA-BLR", "Bengaluru Nelamangala CFA", "Karnataka", "South", 380000, 16.0),
    ("CFA-CHN", "Chennai Sriperumbudur CFA", "Tamil Nadu", "South", 310000, 19.5),
    ("CFA-HYD", "Hyderabad Shamshabad CFA", "Telangana", "South", 295000, 17.5),
]

SKUS = [
    ("SKU-01", "CrispBite Masala Chips 52g", "Snacks", 20.0, 11.2, 90, 48, 1.85, 0.88),
    ("SKU-02", "GoldenCrunch Butter Cookies 150g", "Snacks", 45.0, 25.5, 120, 36, 1.55, 0.72),
    ("SKU-03", "DesiMix Bhujia Sev 200g", "Snacks", 65.0, 36.8, 120, 24, 1.65, 0.75),
    ("SKU-04", "NutriOats Choco Bar 40g", "Snacks", 35.0, 19.0, 90, 48, 2.05, 0.85),
    ("SKU-05", "PopZest Peri-Peri Makhana 60g", "Snacks", 99.0, 52.0, 75, 24, 2.25, 0.92),
    ("SKU-06", "FreshDairy Probiotic Curd 400g", "Dairy & Beverages", 50.0, 31.5, 18, 16, 1.45, 0.98),
    ("SKU-07", "SunSip Cold Coffee Can 180ml", "Dairy & Beverages", 45.0, 23.0, 60, 24, 2.15, 0.94),
    ("SKU-08", "PureVita Almond Milk 200ml", "Dairy & Beverages", 60.0, 34.0, 45, 24, 1.90, 0.95),
    ("SKU-09", "MangoBurst Tetra Juice 1L", "Dairy & Beverages", 110.0, 64.0, 90, 12, 1.75, 0.82),
    ("SKU-10", "ElectroFuel ORS Drink 200ml", "Dairy & Beverages", 30.0, 15.5, 75, 36, 2.30, 0.90),
    ("SKU-11", "HerbGlow Neem Face Wash 100ml", "Personal Care", 145.0, 62.0, 365, 24, 1.60, 0.40),
    ("SKU-12", "SilkStrand Anti-Dandruff Shampoo 180ml", "Personal Care", 190.0, 84.0, 365, 24, 1.50, 0.35),
    ("SKU-13", "AquaShield Bath Soap 4x100g", "Personal Care", 160.0, 79.0, 365, 18, 1.40, 0.30),
    ("SKU-14", "MintSpark Herbal Toothpaste 150g", "Personal Care", 115.0, 54.0, 365, 24, 1.35, 0.32),
    ("SKU-15", "SunSafe SPF50 Gel Sunscreen 50g", "Personal Care", 299.0, 118.0, 270, 18, 2.10, 0.55),
    ("SKU-16", "NightShield Liquid Vaporiser Refill 45ml", "Home Care", 85.0, 41.0, 365, 36, 1.50, 0.38),
    ("SKU-17", "SparkleMax Dishwash Gel 500ml", "Home Care", 135.0, 63.0, 365, 18, 1.45, 0.34),
    ("SKU-18", "PureFloor Citrus Disinfectant 1L", "Home Care", 185.0, 88.0, 365, 12, 1.40, 0.36),
    ("SKU-19", "FabricBreeze Liquid Detergent 1L", "Home Care", 220.0, 102.0, 365, 12, 1.65, 0.35),
    ("SKU-20", "AirMist Lavender Room Spray 220ml", "Home Care", 165.0, 74.0, 365, 24, 1.70, 0.42),
]

SOPS = [
    ("SOP-OC-01", "Q-Commerce Dark Store Stockout Penalty Shield", "Q-Commerce",
     "blinkit zepto instamart dark store stockout penalty fill rate sla allocation surge",
     "1. Trigger MIP reallocation whenever predicted Q-Comm fill rate drops below 92%. 2. Cap single dark-store transfer at 85% backroom slot capacity. 3. Route highest-penalty SKUs (Snacks & Beverages) first while holding the GT floor.",
     "Cuts Q-Commerce SLA stockout penalties by 38%–52% during promo surges."),
    ("SOP-OC-02", "General Trade (GT) Kirana Equity Protection Floor", "General Trade",
     "kirana general trade gt distributor floor equity channel conflict allocation margin",
     "1. Enforce minimum 85% hard fill-rate floor across Tier-1/Tier-2 GT distributors during CFA shortages. 2. Never starve staple SKUs (Soap, Toothpaste, Vaporiser Refill) to fund Q-Comm flash discounts. 3. Communicate revised dispatch ETA within 4 hours via distributor portal.",
     "Prevents GT distributor churn and preserves 55%–65% core national volume base."),
    ("SOP-OC-03", "FEFO Expiry Write-Off Prevention Protocol (<45d RSL)", "FEFO / Expiry",
     "fefo expiry shelf life perishable curd milk juice write off markdown transfer batch",
     "1. Flag all batches with Remaining Shelf Life (RSL) <= 60 days (Warning) and <= 30 days (Critical). 2. Reroute short-RSL Dairy/Snack batches to high-velocity Q-Comm dark stores (3x faster sell-through than GT). 3. Trigger automated 12%–18% flash promo if RSL drops below 18 days.",
     "Reduces perishable expiry write-offs from 5.2% to under 1.8% of batch value."),
    ("SOP-OC-04", "Promo-Lift & Cross-SKU Cannibalization Guardrail", "S&OP / Promo",
     "promo promotion discount cannibalization bullwhip spike forecast override sales ops",
     "1. Require 72-hour advance promo lock from Commercial/Brand teams before Q-Comm flash sales. 2. Apply category cannibalization factor (18%–28% within Snacks/Beverages) so baseline sister SKUs are not over-ordered. 3. Track Forecast Value Added (FVA) on every manual Sales override.",
     "Eliminates upstream bullwhip panic orders and reduces post-promo overstock by 29%."),
    ("SOP-OC-05", "CFA Supply Shock Triage & Inter-Depot Transfer", "CFA / Network",
     "cfa depot shortage supply shock transfer mumbai delhi bengaluru chennai hyderabad",
     "1. On >=15% CFA shortfall, immediately run Joint Margin + SLA + FEFO MIP Optimizer. 2. Evaluate inter-CFA trunking from surplus regional depots if transfer cost < 60% of Q-Comm penalty. 3. Dispatch ERP/WMS reallocation webhook upon S&OP approval.",
     "Recovers +6% to +12% weekly net contribution under supply shock conditions."),
    ("SOP-OC-06", "Asymmetric Cost ML Thresholding & PSI Drift Playbook", "ML / Governance",
     "ml model drift psi random forest recall threshold 0.42 retrain forecast accuracy wmape bias",
     "1. Operate stockout classifier at cost-tuned threshold 0.42 (reflecting 6x Q-Comm stockout cost vs overstock holding cost). 2. Monitor Population Stability Index (PSI) weekly; trigger retraining pipeline in Jenkins CI whenever PSI >= 0.20 on promo_lift_ratio or qcomm_order_velocity.",
     "Maintains >=90% stockout recall through festival and monsoon demand regime shifts."),
    ("SOP-OC-07", "Q-Commerce Working Capital & Margin Parity Audit", "Finance / Margin",
     "margin working capital listing fee ad spend credit days net contribution parity",
     "1. Compute true Net Contribution = Gross Margin - Q-Comm platform fee (14%–19%) - Ad/Visibility burn - Stockout penalty. 2. Compare against GT net margin (after 21–30 day credit financing cost). 3. Rebalance promo funding if Q-Comm net margin falls 200 bps below GT.",
     "Protects brand EBITDA against Q-Comm listing and visibility fee inflation."),
    ("SOP-OC-08", "Dark Store Micro-Batch Break-Bulk Execution", "Warehouse / CFA",
     "break bulk pallet micro batch dispatch dark store pick pack sla cadence",
     "1. Dedicate fast-moving break-bulk pick zone at Metro CFAs for Blinkit/Zepto/Instamart daily indents. 2. Pre-stage top 8 velocity SKUs in smaller inner packs to meet 24-hour dark store replenishment windows without delaying GT truckloads.",
     "Cuts dark-store dispatch lead time from 36h to 14h while keeping GT OTIF >=94%."),
    ("SOP-OC-09", "S&OP Consensus Exception Review & Override Governance", "S&OP / Governance",
     "sop consensus sales operations finance override bias wmape governance blame cycle",
     "1. Log every Sales/Finance override over statistical forecast with reason code (Promo, Distribution Gain, Weather). 2. Measure 26-week WMAPE and Forecast Bias per team. 3. Auto-escalate persistent positive bias > +12% to monthly S&OP executive review.",
     "Resolves Sales vs. Ops blame cycles and improves forecast accuracy by 7–11 pp."),
    ("SOP-OC-10", "Cold-Chain & High-Velocity Dairy Replenishment Cadence", "Cold Chain",
     "dairy curd cold chain temperature perishable daily replenishment spoilage",
     "1. Enforce daily replenishment for <21-day RSL dairy SKUs with strict FEFO batch picking. 2. Cap dark-store safety stock at 1.4 days of cover to prevent temperature-excursion spoilage. 3. Monitor hourly POS velocity to catch early stockout signals.",
     "Achieves 95% on-shelf availability on dairy with <2.5% spoilage."),
    ("SOP-OC-11", "Distributor Credit Stretch & Stockist Incentive Alignment", "General Trade",
     "distributor credit cycle stockist working capital incentive kirana pushback",
     "1. Pair GT fill-rate protection (>=85%) with tiered early-settlement rebates for urban stockists facing Q-Comm competition. 2. Prioritize high-turn Home Care & Personal Care bundles for GT trade schemes.",
     "Stabilizes distributor cash conversion and protects Tier-1/Tier-2 kirana shelf share."),
    ("SOP-OC-12", "AWS + Jenkins Automated Model & Guardrail CI/CD Gate", "DevOps / MLOps",
     "aws jenkins docker ci cd pipeline gate ecr ecs fargate hallucination safe abstain",
     "1. Every Git push triggers Jenkinsfile stages: Lint -> Pytest -> ML Recall Gate (>=90%) -> 200-Query Prompt A/B Gate (0% hallucination required) -> Docker build -> AWS ECR push -> ECS Fargate blue/green deploy. 2. Auto-rollback on /healthz failure.",
     "Guarantees zero unverified AI prompt or optimization regressions reach production."),
]


def seed_database(force: bool = False) -> dict:
    os.makedirs(DB_DIR, exist_ok=True)
    if os.path.exists(DB_PATH) and not force:
        conn = sqlite3.connect(DB_PATH)
        cnt = conn.execute("SELECT COUNT(*) FROM daily_demand").fetchone()[0]
        conn.close()
        if cnt >= 150000:
            return {"db_path": DB_PATH, "daily_demand_rows": cnt, "rebuilt": False}

    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    rng = np.random.default_rng(42)
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.executescript("""
    CREATE TABLE cfas (
        cfa_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        city TEXT NOT NULL,
        region TEXT NOT NULL,
        weekly_capacity_units INTEGER NOT NULL,
        avg_lead_time_hrs REAL NOT NULL
    );

    CREATE TABLE skus (
        sku_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        category TEXT NOT NULL,
        mrp_inr REAL NOT NULL,
        unit_cost_inr REAL NOT NULL,
        shelf_life_days INTEGER NOT NULL,
        case_pack INTEGER NOT NULL,
        promo_elasticity REAL NOT NULL,
        fefo_sensitivity REAL NOT NULL
    );

    CREATE TABLE nodes (
        node_id TEXT PRIMARY KEY,
        cfa_id TEXT NOT NULL,
        name TEXT NOT NULL,
        channel TEXT NOT NULL,
        partner TEXT NOT NULL,
        tier TEXT NOT NULL,
        daily_slot_cap INTEGER NOT NULL,
        channel_fee_pct REAL NOT NULL,
        stockout_penalty_inr REAL NOT NULL,
        sla_target_fill_pct REAL NOT NULL,
        credit_days INTEGER NOT NULL,
        FOREIGN KEY (cfa_id) REFERENCES cfas(cfa_id)
    );

    CREATE TABLE daily_demand (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        day_date TEXT NOT NULL,
        week_num INTEGER NOT NULL,
        cfa_id TEXT NOT NULL,
        node_id TEXT NOT NULL,
        channel TEXT NOT NULL,
        sku_id TEXT NOT NULL,
        forecast_units INTEGER NOT NULL,
        actual_demand_units INTEGER NOT NULL,
        allocated_units INTEGER NOT NULL,
        fulfilled_units INTEGER NOT NULL,
        stockout_units INTEGER NOT NULL,
        promo_flag INTEGER NOT NULL,
        promo_lift_ratio REAL NOT NULL,
        net_margin_inr REAL NOT NULL,
        penalty_inr REAL NOT NULL,
        expiry_writeoff_inr REAL NOT NULL
    );

    CREATE TABLE batch_inventory (
        batch_id TEXT PRIMARY KEY,
        cfa_id TEXT NOT NULL,
        sku_id TEXT NOT NULL,
        mfg_date TEXT NOT NULL,
        expiry_date TEXT NOT NULL,
        rsl_days INTEGER NOT NULL,
        qty_units INTEGER NOT NULL,
        value_inr REAL NOT NULL,
        risk_band TEXT NOT NULL,
        recommended_action TEXT NOT NULL
    );

    CREATE TABLE sop_policies (
        sop_id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        scope TEXT NOT NULL,
        keywords TEXT NOT NULL,
        steps TEXT NOT NULL,
        impact TEXT NOT NULL
    );

    CREATE TABLE webhook_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        created_at TEXT NOT NULL,
        event_type TEXT NOT NULL,
        target_system TEXT NOT NULL,
        cfa_id TEXT NOT NULL,
        payload_summary TEXT NOT NULL,
        status TEXT NOT NULL
    );

    CREATE TABLE copilot_feedback (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        created_at TEXT NOT NULL,
        variant TEXT NOT NULL,
        query TEXT NOT NULL,
        accepted INTEGER NOT NULL
    );

    CREATE INDEX idx_dd_cfa_sku ON daily_demand(cfa_id, sku_id);
    CREATE INDEX idx_dd_node_week ON daily_demand(node_id, week_num);
    CREATE INDEX idx_dd_channel ON daily_demand(channel);
    """)

    cur.executemany("INSERT INTO cfas VALUES (?,?,?,?,?,?)", CFAS)
    cur.executemany("INSERT INTO skus VALUES (?,?,?,?,?,?,?,?,?)", SKUS)
    cur.executemany("INSERT INTO sop_policies VALUES (?,?,?,?,?,?)", SOPS)

    # 60 nodes: 5 Q-Comm dark stores + 7 GT distributors per CFA (25 Q-Comm + 35 GT)
    qcomm_partners = ["Blinkit", "Zepto", "Swiggy Instamart", "Blinkit", "Zepto"]
    gt_zones = ["Central Stockist", "Suburban Dist", "North Kirana Hub", "South Wholesale", "East Stockist", "West Kirana Hub", "Peri-Urban Dist"]
    nodes = []
    for cfa_id, cfa_name, city, region, _, _ in CFAS:
        city_short = city.split()[0]
        for idx, partner in enumerate(qcomm_partners, 1):
            nid = f"QC-{cfa_id[-3:]}-{idx:02d}"
            nodes.append((
                nid, cfa_id, f"{partner} {city_short} Dark Store #{idx}",
                "Q-Commerce", partner, "Metro",
                int(rng.integers(2400, 3900)),
                round(float(rng.uniform(15.5, 19.5)), 1),   # compressed Q-comm platform + ad fee
                round(float(rng.uniform(14.0, 24.0)), 2),   # steep SLA stockout penalty per unit
                95.0,
                7
            ))
        for idx, zname in enumerate(gt_zones, 1):
            nid = f"GT-{cfa_id[-3:]}-{idx:02d}"
            tier = "Tier-1" if idx <= 4 else "Tier-2"
            nodes.append((
                nid, cfa_id, f"{city_short} {zname} #{idx}",
                "General Trade", "GT Distributor", tier,
                int(rng.integers(3200, 5600)),
                round(float(rng.uniform(11.0, 14.5)), 1),   # distributor margin + credit carry
                round(float(rng.uniform(3.5, 6.5)), 2),     # lower contractual penalty, high relationship risk
                88.0,
                int(rng.integers(21, 35))
            ))
    cur.executemany("INSERT INTO nodes VALUES (?,?,?,?,?,?,?,?,?,?,?)", nodes)

    # Generate 130 days x 60 nodes x 20 SKUs = 156,000 realistic daily records
    start_dt = date(2026, 8, 1)
    sku_map = {s[0]: s for s in SKUS}
    node_base = {n[0]: float(rng.uniform(0.78, 1.32)) for n in nodes}
    sku_base = {s[0]: float(rng.uniform(22, 68)) for s in SKUS}

    rows = []
    for d in range(130):
        dt = start_dt + timedelta(days=d)
        dt_str = dt.isoformat()
        week_num = (d // 7) + 1
        is_weekend = 1 if dt.weekday() >= 5 else 0
        # Festival / surge regime in last 30 days (triggers genuine PSI drift >= 0.20!)
        is_surge_window = 1 if d >= 100 else 0
        seasonal = 1.0 + 0.12 * np.sin(2 * np.pi * d / 30.0) + (0.24 if is_surge_window else 0.0)

        for n in nodes:
            nid, cfa_id, _, channel, _, _, _, fee_pct, pen_inr, _, _ = n
            is_qc = (channel == "Q-Commerce")
            chan_scale = 0.88 if is_qc else 1.24
            promo_prob = (0.28 if is_surge_window else 0.15) if is_qc else (0.10 if is_surge_window else 0.06)

            for s in SKUS:
                sid, _, cat, mrp, cost, shelf_life, _, elast, fefo_sens = s
                promo = 1 if rng.random() < promo_prob else 0
                lift = round(float(1.0 + (elast - 1.0) * (1.15 if is_qc else 0.65) + rng.normal(0, 0.08)), 2) if promo else 1.0
                lift = max(1.0, lift)

                base_mu = sku_base[sid] * node_base[nid] * chan_scale * seasonal * (1.16 if (is_qc and is_weekend) else 1.0)
                forecast = max(4, int(round(base_mu * (1.0 + rng.normal(0.02, 0.09)))))
                actual = max(3, int(round(base_mu * lift * (1.0 + rng.normal(0.0, 0.14 if is_qc else 0.09)))))

                # Simulate unoptimized legacy allocation causing real Q-comm surge stockouts + GT squeezes
                supply_ratio = float(rng.uniform(0.76, 1.04)) if (promo or is_surge_window) else float(rng.uniform(0.90, 1.08))
                allocated = max(2, int(round(forecast * supply_ratio)))
                fulfilled = min(actual, allocated)
                stockout = max(0, actual - fulfilled)

                unit_net_margin = max(1.5, mrp * (1.0 - fee_pct / 100.0) - cost)
                net_margin = round(fulfilled * unit_net_margin, 2)
                penalty = round(stockout * pen_inr, 2)
                overstock = max(0, allocated - actual)
                expiry_loss = round(overstock * cost * (0.22 if shelf_life <= 45 else 0.05 if shelf_life <= 90 else 0.006), 2)

                rows.append((
                    dt_str, week_num, cfa_id, nid, channel, sid,
                    forecast, actual, allocated, fulfilled, stockout,
                    promo, lift, net_margin, penalty, expiry_loss
                ))

        if len(rows) >= 24000:
            cur.executemany("""
                INSERT INTO daily_demand (
                    day_date, week_num, cfa_id, node_id, channel, sku_id,
                    forecast_units, actual_demand_units, allocated_units, fulfilled_units,
                    stockout_units, promo_flag, promo_lift_ratio, net_margin_inr, penalty_inr, expiry_writeoff_inr
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, rows)
            rows.clear()

    if rows:
        cur.executemany("""
            INSERT INTO daily_demand (
                day_date, week_num, cfa_id, node_id, channel, sku_id,
                forecast_units, actual_demand_units, allocated_units, fulfilled_units,
                stockout_units, promo_flag, promo_lift_ratio, net_margin_inr, penalty_inr, expiry_writeoff_inr
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, rows)

    # Seed 450 FEFO inventory batches across 5 CFAs x 20 SKUs
    today = date(2026, 12, 13)
    batches = []
    b_seq = 1
    for cfa_id, _, _, _, _, _ in CFAS:
        for s in SKUS:
            sid, sname, cat, mrp, cost, shelf_life, _, _, _ = s
            # 4-5 batches per CFA-SKU with realistic RSL distribution
            n_lots = 5 if shelf_life <= 90 else 4
            for lot in range(n_lots):
                if shelf_life <= 45:
                    rsl = int(rng.integers(5, shelf_life))
                elif shelf_life <= 120:
                    rsl = int(rng.integers(14, shelf_life))
                else:
                    rsl = int(rng.integers(32, shelf_life))
                mfg = today - timedelta(days=max(1, shelf_life - rsl))
                exp = today + timedelta(days=rsl)
                qty = int(rng.integers(450, 4200))
                val = round(qty * cost, 2)
                if rsl <= 30:
                    band = "CRITICAL"
                    act = "FEFO Reroute to Top Q-Comm Dark Stores + 15% Flash Promo (SOP-OC-03)"
                elif rsl <= 60:
                    band = "WARNING"
                    act = "Prioritise FEFO Pick Queue ahead of Fresh Lots (SOP-OC-03)"
                else:
                    band = "HEALTHY"
                    act = "Standard Multi-Echelon Allocation"
                batches.append((
                    f"BCH-{cfa_id[-3:]}-{b_seq:04d}", cfa_id, sid,
                    mfg.isoformat(), exp.isoformat(), rsl, qty, val, band, act
                ))
                b_seq += 1

    cur.executemany("INSERT INTO batch_inventory VALUES (?,?,?,?,?,?,?,?,?,?)", batches)

    # Seed initial A/B telemetry & sample webhook audit
    cur.execute("""
        INSERT INTO webhook_logs (created_at, event_type, target_system, cfa_id, payload_summary, status)
        VALUES ('2026-12-13T09:15:00Z', 'FEFO_CRITICAL_REROUTE', 'SAP_WMS_WEBHOOK', 'CFA-MUM',
                'Rerouted 1,850 units FreshDairy Curd (RSL 9d) -> Blinkit/Zepto Mumbai Dark Stores', 'DELIVERED (200 OK)')
    """)
    for i in range(86):
        cur.execute("INSERT INTO copilot_feedback (created_at, variant, query, accepted) VALUES ('2026-12-13T08:00:00Z','B','seeded_eval',1)")
    for i in range(14):
        cur.execute("INSERT INTO copilot_feedback (created_at, variant, query, accepted) VALUES ('2026-12-13T08:00:00Z','B','seeded_eval',0)")
    for i in range(70):
        cur.execute("INSERT INTO copilot_feedback (created_at, variant, query, accepted) VALUES ('2026-12-13T08:00:00Z','A','seeded_eval',1)")
    for i in range(30):
        cur.execute("INSERT INTO copilot_feedback (created_at, variant, query, accepted) VALUES ('2026-12-13T08:00:00Z','A','seeded_eval',0)")

    conn.commit()
    total_dd = cur.execute("SELECT COUNT(*) FROM daily_demand").fetchone()[0]
    total_b = cur.execute("SELECT COUNT(*) FROM batch_inventory").fetchone()[0]
    conn.close()
    return {"db_path": DB_PATH, "daily_demand_rows": total_dd, "batch_rows": total_b, "rebuilt": True}


if __name__ == "__main__":
    print(seed_database(force=True))
