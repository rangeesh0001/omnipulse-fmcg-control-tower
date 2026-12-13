"""
Joint Margin + Q-Commerce SLA + GT Kirana Protection + FEFO Expiry Optimizer.
Uses PuLP (CBC) when available, with automatic exact SciPy HiGHS LP/MIP fallback
for deterministic optimality across all Python environments.
"""
import sqlite3
from typing import Dict, Any, List
import numpy as np
from scipy.optimize import linprog
from .seed_data import DB_PATH

try:
    import pulp
    HAS_PULP = True
except ImportError:
    HAS_PULP = False


def run_mip_allocation(
    cfa_id: str = "CFA-MUM",
    supply_shock_pct: float = 20.0,
    gt_floor_pct: float = 85.0,
    qcomm_penalty_mult: float = 1.0,
    fefo_priority_weight: float = 1.0,
) -> Dict[str, Any]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    cfa_filter = "" if cfa_id == "ALL" else "AND dd.cfa_id = ?"
    params = [] if cfa_id == "ALL" else [cfa_id]

    rows = conn.execute(f"""
        SELECT
            dd.cfa_id, dd.node_id, n.name AS node_name, dd.channel, n.partner,
            n.daily_slot_cap, n.channel_fee_pct, n.stockout_penalty_inr,
            dd.sku_id, s.name AS sku_name, s.category, s.mrp_inr, s.unit_cost_inr,
            s.shelf_life_days, s.fefo_sensitivity,
            SUM(dd.actual_demand_units) AS demand_7d
        FROM daily_demand dd
        JOIN nodes n ON dd.node_id = n.node_id
        JOIN skus s ON dd.sku_id = s.sku_id
        WHERE dd.week_num = (SELECT MAX(week_num) FROM daily_demand)
        {cfa_filter}
        GROUP BY dd.cfa_id, dd.node_id, dd.sku_id
    """, params).fetchall()

    exp_rows = conn.execute("""
        SELECT cfa_id, sku_id, SUM(CASE WHEN rsl_days <= 45 THEN qty_units ELSE 0 END) AS exp_qty
        FROM batch_inventory GROUP BY cfa_id, sku_id
    """).fetchall()
    exp_map = {(r["cfa_id"], r["sku_id"]): r["exp_qty"] for r in exp_rows}
    conn.close()

    if not rows:
        return {"error": "No demand data found for CFA"}

    sku_total_demand: Dict[tuple, int] = {}
    records = []
    for r in rows:
        key = (r["cfa_id"], r["sku_id"])
        d = int(r["demand_7d"])
        sku_total_demand[key] = sku_total_demand.get(key, 0) + d
        unit_margin = max(2.0, r["mrp_inr"] * (1.0 - r["channel_fee_pct"] / 100.0) - r["unit_cost_inr"])
        eff_penalty = r["stockout_penalty_inr"] * qcomm_penalty_mult if r["channel"] == "Q-Commerce" else r["stockout_penalty_inr"]
        exp_qty = exp_map.get(key, 0)
        fefo_bonus = (
            fefo_priority_weight * r["unit_cost_inr"] * 0.22 * r["fefo_sensitivity"]
            if (r["channel"] == "Q-Commerce" and exp_qty > 0 and r["shelf_life_days"] <= 90)
            else 0.0
        )
        records.append({
            "cfa_id": r["cfa_id"], "node_id": r["node_id"], "node_name": r["node_name"],
            "channel": r["channel"], "partner": r["partner"], "sku_id": r["sku_id"],
            "sku_name": r["sku_name"], "category": r["category"], "demand": d,
            "unit_margin": round(unit_margin, 2), "unit_cost": float(r["unit_cost_inr"]),
            "eff_penalty": round(eff_penalty, 2), "fefo_bonus": round(fefo_bonus, 2),
            "exp_qty": exp_qty, "shelf_life": int(r["shelf_life_days"]),
        })

    shock_factor = max(0.55, 1.0 - supply_shock_pct / 100.0)
    sku_supply = {k: int(round(tot * shock_factor)) for k, tot in sku_total_demand.items()}

    by_cfa_sku: Dict[tuple, List[int]] = {}
    gt_indices = []
    gt_total_demand = 0
    for i, rec in enumerate(records):
        by_cfa_sku.setdefault((rec["cfa_id"], rec["sku_id"]), []).append(i)
        if rec["channel"] == "General Trade":
            gt_indices.append(i)
            gt_total_demand += rec["demand"]

    max_feasible_gt = sum(
        min(sum(records[i]["demand"] for i in idxs if records[i]["channel"] == "General Trade"), sku_supply[key])
        for key, idxs in by_cfa_sku.items()
    )
    target_gt_ratio = min(gt_floor_pct / 100.0, (max_feasible_gt / max(1, gt_total_demand)) * 0.995)

    # Solve exact LP/MIP via PuLP (CBC) or SciPy HiGHS
    n_vars = len(records)
    if HAS_PULP:
        prob = pulp.LpProblem("OmniPulse_Allocation_MIP", pulp.LpMaximize)
        alloc_vars = [pulp.LpVariable(f"x_{i}", lowBound=0, upBound=records[i]["demand"]) for i in range(n_vars)]
        # Since shortage s_i = d_i - x_i, maximizing (margin + fefo)*x_i - pen*(d_i - x_i) == maximizing (margin + fefo + pen)*x_i
        prob += pulp.lpSum((records[i]["unit_margin"] + records[i]["fefo_bonus"] + records[i]["eff_penalty"]) * alloc_vars[i] for i in range(n_vars))
        for key, idxs in by_cfa_sku.items():
            prob += pulp.lpSum(alloc_vars[i] for i in idxs) <= sku_supply[key]
        prob += pulp.lpSum(alloc_vars[i] for i in gt_indices) >= target_gt_ratio * gt_total_demand
        prob.solve(pulp.PULP_CBC_CMD(msg=False))
        solver_status = pulp.LpStatus[prob.status]
        mip_allocs = [float(pulp.value(v) or 0.0) for v in alloc_vars]
    else:
        # Exact SciPy HiGHS Linear Program: minimize -c^T x
        c = np.array([-(r["unit_margin"] + r["fefo_bonus"] + r["eff_penalty"]) for r in records], dtype=float)
        A_ub_rows = []
        b_ub = []
        for key, idxs in by_cfa_sku.items():
            row = np.zeros(n_vars, dtype=float)
            row[idxs] = 1.0
            A_ub_rows.append(row)
            b_ub.append(float(sku_supply[key]))
        # GT kirana floor: -sum(x_gt) <= -target_gt_ratio * gt_total_demand
        gt_row = np.zeros(n_vars, dtype=float)
        gt_row[gt_indices] = -1.0
        A_ub_rows.append(gt_row)
        b_ub.append(-float(target_gt_ratio * gt_total_demand))

        bounds = [(0.0, float(r["demand"])) for r in records]
        res = linprog(c, A_ub=np.vstack(A_ub_rows), b_ub=np.array(b_ub), bounds=bounds, method="highs")
        solver_status = "Optimal" if res.success else f"Failed: {res.message}"
        mip_allocs = [float(v) for v in res.x] if res.success else [r["demand"] * shock_factor for r in records]

    def eval_plan(allocs: List[float]) -> Dict[str, Any]:
        tot_margin = tot_pen = tot_fefo = 0.0
        qc_d = qc_a = gt_d = gt_a = 0.0
        for i, rec in enumerate(records):
            a = allocs[i]
            sh = max(0.0, rec["demand"] - a)
            tot_margin += a * rec["unit_margin"]
            tot_pen += sh * rec["eff_penalty"]
            tot_fefo += a * rec["fefo_bonus"]
            if rec["channel"] == "Q-Commerce":
                qc_d += rec["demand"]; qc_a += a
            else:
                gt_d += rec["demand"]; gt_a += a
        return {
            "net_contribution_inr": round(tot_margin - tot_pen + tot_fefo, 0),
            "gross_margin_inr": round(tot_margin, 0),
            "penalty_inr": round(tot_pen, 0),
            "fefo_value_saved_inr": round(tot_fefo, 0),
            "qcomm_fill_pct": round(100.0 * qc_a / max(1.0, qc_d), 1),
            "gt_fill_pct": round(100.0 * gt_a / max(1.0, gt_d), 1),
            "overall_fill_pct": round(100.0 * (qc_a + gt_a) / max(1.0, qc_d + gt_d), 1),
        }

    prop_allocs = [rec["demand"] * shock_factor for rec in records]
    qfirst_allocs = [0.0] * n_vars
    for key, idxs in by_cfa_sku.items():
        rem = float(sku_supply[key])
        for i in idxs:
            if records[i]["channel"] == "Q-Commerce":
                take = min(rem, float(records[i]["demand"]))
                qfirst_allocs[i] = take
                rem -= take
        gt_d_sku = sum(records[i]["demand"] for i in idxs if records[i]["channel"] == "General Trade")
        for i in idxs:
            if records[i]["channel"] == "General Trade":
                qfirst_allocs[i] = rem * (records[i]["demand"] / max(1.0, gt_d_sku))

    mip_res = eval_plan(mip_allocs)
    prop_res = eval_plan(prop_allocs)
    qfirst_res = eval_plan(qfirst_allocs)

    actions = []
    for i, rec in enumerate(records):
        delta = mip_allocs[i] - prop_allocs[i]
        if abs(delta) >= 25:
            actions.append({
                "cfa_id": rec["cfa_id"], "node_id": rec["node_id"], "node_name": rec["node_name"],
                "channel": rec["channel"], "sku_id": rec["sku_id"], "sku_name": rec["sku_name"],
                "category": rec["category"], "demand_units": rec["demand"],
                "proportional_units": int(round(prop_allocs[i])),
                "optimized_units": int(round(mip_allocs[i])),
                "delta_units": int(round(delta)),
                "fill_pct": round(100.0 * mip_allocs[i] / max(1, rec["demand"]), 1),
                "penalty_rate_inr": rec["eff_penalty"],
                "fefo_protected": rec["fefo_bonus"] > 0,
            })
    actions.sort(key=lambda x: abs(x["delta_units"]), reverse=True)

    return {
        "solver_status": solver_status,
        "solver_engine": "PuLP-CBC" if HAS_PULP else "SciPy-HiGHS",
        "cfa_id": cfa_id,
        "parameters": {
            "supply_shock_pct": supply_shock_pct,
            "gt_floor_pct": gt_floor_pct,
            "effective_gt_floor_pct": round(target_gt_ratio * 100.0, 1),
            "qcomm_penalty_mult": qcomm_penalty_mult,
            "fefo_priority_weight": fefo_priority_weight,
        },
        "mip_optimized": mip_res,
        "baseline_proportional": prop_res,
        "baseline_qcomm_first": qfirst_res,
        "lift_vs_proportional_inr": round(mip_res["net_contribution_inr"] - prop_res["net_contribution_inr"], 0),
        "penalty_avoided_vs_proportional_inr": round(prop_res["penalty_inr"] - mip_res["penalty_inr"], 0),
        "gt_fill_protected_vs_qfirst_pp": round(mip_res["gt_fill_pct"] - qfirst_res["gt_fill_pct"], 1),
        "top_reallocations": actions[:18],
    }
