"""
Executive Multi-Sheet Excel / Power BI-Ready Workbook Exporter (openpyxl)
with live SUM/AVERAGE formulas, clean financial formatting, and 4 structured tabs.
"""
import io
import sqlite3
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from .seed_data import DB_PATH
from .optimizer import run_mip_allocation
from .ml_engine import compute_ml_analytics


def build_excel_report(cfa_id: str = "CFA-MUM", supply_shock_pct: float = 20.0, gt_floor_pct: float = 85.0) -> bytes:
    wb = Workbook()
    navy_fill = PatternFill("solid", fgColor="1B365D")
    sub_fill = PatternFill("solid", fgColor="E2E8F0")
    white_bold = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    dark_bold = Font(name="Calibri", size=10, bold=True, color="0F172A")

    # Sheet 1: Executive Summary
    ws1 = wb.active
    ws1.title = "Executive_Summary"
    opt = run_mip_allocation(cfa_id=cfa_id, supply_shock_pct=supply_shock_pct, gt_floor_pct=gt_floor_pct)
    ml = compute_ml_analytics()

    ws1.append(["OmniPulse Control Tower — Executive S&OP Allocation Pack"])
    ws1["A1"].font = Font(name="Calibri", size=14, bold=True, color="1B365D")
    ws1.append(["CFA Scope", cfa_id, "Supply Shock (%)", supply_shock_pct, "GT Kirana Floor (%)", gt_floor_pct])
    ws1.append([])
    ws1.append(["Plan / Strategy", "Net Contribution (INR)", "Gross Margin (INR)", "SLA Penalties (INR)", "FEFO Saved (INR)", "Q-Comm Fill %", "GT Kirana Fill %"])
    for c in ws1[4]:
        c.fill = navy_fill; c.font = white_bold; c.alignment = Alignment(horizontal="center")

    for label, key in [
        ("OmniPulse PuLP MIP (Optimized)", "mip_optimized"),
        ("Baseline A: Proportional Split", "baseline_proportional"),
        ("Baseline B: Naive Q-Comm First", "baseline_qcomm_first"),
    ]:
        m = opt[key]
        ws1.append([
            label, m["net_contribution_inr"], m["gross_margin_inr"], m["penalty_inr"],
            m["fefo_value_saved_inr"], m["qcomm_fill_pct"], m["gt_fill_pct"]
        ])

    ws1.append(["MIP Lift vs Proportional", "=B5-B6", "=C5-C6", "=D6-D5", "=E5-E6", "=F5-F6", "=G5-G6"])
    for c in ws1[8]:
        c.fill = sub_fill; c.font = dark_bold

    # Sheet 2: MIP Allocation Plan
    ws2 = wb.create_sheet("MIP_Allocation_Plan")
    headers2 = ["CFA", "Node ID", "Node Name", "Channel", "SKU", "Category", "7d Demand", "Proportional", "MIP Optimized", "Delta Units", "Fill %", "Penalty/Unit (INR)"]
    ws2.append(headers2)
    for c in ws2[1]:
        c.fill = navy_fill; c.font = white_bold
    for a in opt["top_reallocations"]:
        ws2.append([
            a["cfa_id"], a["node_id"], a["node_name"], a["channel"], a["sku_name"], a["category"],
            a["demand_units"], a["proportional_units"], a["optimized_units"], a["delta_units"], a["fill_pct"], a["penalty_rate_inr"]
        ])
    last_r = len(opt["top_reallocations"]) + 1
    ws2.append(["TOTAL", "", "", "", "", "", f"=SUM(G2:G{last_r})", f"=SUM(H2:H{last_r})", f"=SUM(I2:I{last_r})", f"=SUM(J2:J{last_r})", f"=AVERAGE(K2:K{last_r})", ""])
    for c in ws2[last_r + 1]:
        c.fill = sub_fill; c.font = dark_bold

    # Sheet 3: FEFO Expiry Radar
    ws3 = wb.create_sheet("FEFO_Expiry_Radar")
    ws3.append(["Batch ID", "CFA", "SKU", "Category", "Expiry Date", "RSL Days", "Qty Units", "Exposure (INR)", "Risk Band", "Recommended Action"])
    for c in ws3[1]:
        c.fill = navy_fill; c.font = white_bold
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    batches = conn.execute("""
        SELECT b.batch_id, b.cfa_id, s.name AS sku_name, s.category, b.expiry_date, b.rsl_days, b.qty_units, b.value_inr, b.risk_band, b.recommended_action
        FROM batch_inventory b JOIN skus s ON b.sku_id = s.sku_id
        WHERE b.rsl_days <= 60 ORDER BY b.rsl_days ASC LIMIT 60
    """).fetchall()
    conn.close()
    for b in batches:
        ws3.append([b["batch_id"], b["cfa_id"], b["sku_name"], b["category"], b["expiry_date"], b["rsl_days"], b["qty_units"], b["value_inr"], b["risk_band"], b["recommended_action"]])
    if batches:
        lr3 = len(batches) + 1
        ws3.append(["TOTAL AT-RISK", "", "", "", "", f"=AVERAGE(F2:F{lr3})", f"=SUM(G2:G{lr3})", f"=SUM(H2:H{lr3})", "", ""])
        for c in ws3[lr3 + 1]:
            c.fill = sub_fill; c.font = dark_bold

    # Sheet 4: ML Benchmarks & PSI Drift
    ws4 = wb.create_sheet("ML_Benchmarks_PSI")
    ws4.append(["Model", "Threshold", "Recall %", "Precision %", "F1 %", "ROC-AUC", "Asymmetric Cost Index"])
    for c in ws4[1]:
        c.fill = navy_fill; c.font = white_bold
    for m in ml["classifier_benchmarks"]:
        ws4.append([m["model"], m["threshold"], m["recall_pct"], m["precision_pct"], m["f1_pct"], m["roc_auc"], m["asymmetric_cost_index"]])
    ws4.append([])
    ws4.append(["PSI Feature", "Label", "PSI Value", "Status"])
    for f in ml["psi_drift_features"]:
        ws4.append([f["feature"], f["label"], f["psi"], f["status"]])

    for ws in (ws1, ws2, ws3, ws4):
        for col in ws.columns:
            max_len = max(len(str(cell.value or "")) for cell in col)
            ws.column_dimensions[col[0].column_letter].width = min(42, max(12, max_len + 3))

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
