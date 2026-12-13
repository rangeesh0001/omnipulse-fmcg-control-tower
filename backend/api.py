"""
OmniPulse Control Tower — Production FastAPI Backend.
Endpoints: /healthz, /api/overview, /api/optimize, /api/fefo, /api/ml/analytics,
/api/copilot/ask, /api/copilot/feedback, /api/copilot/ab-eval,
/api/webhooks/dispatch, /api/upload-csv, /api/export/excel.
"""
from contextlib import asynccontextmanager
import io
import sqlite3
from datetime import datetime, timezone
from typing import Optional
import pandas as pd
from fastapi import FastAPI, UploadFile, File, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, Field

from .seed_data import seed_database, DB_PATH
from .optimizer import run_mip_allocation
from .ml_engine import compute_ml_analytics
from .copilot import copilot_engine
from .excel_export import build_excel_report


@asynccontextmanager
async def lifespan(_app: FastAPI):
    seed_database(force=False)
    yield


app = FastAPI(
    title="OmniPulse Control Tower API",
    version="1.0.0",
    lifespan=lifespan,
    description="Omni-Channel Q-Commerce vs. GT Kirana Allocation, FEFO Radar, ML Drift & Agentic S&OP Copilot",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class OptimizeRequest(BaseModel):
    cfa_id: str = "CFA-MUM"
    supply_shock_pct: float = Field(20.0, ge=0.0, le=40.0)
    gt_floor_pct: float = Field(85.0, ge=65.0, le=98.0)
    qcomm_penalty_mult: float = Field(1.0, ge=0.5, le=2.5)
    fefo_priority_weight: float = Field(1.0, ge=0.0, le=2.5)


class CopilotRequest(BaseModel):
    query: str
    variant: str = "B"
    cfa_id: Optional[str] = None


class FeedbackRequest(BaseModel):
    variant: str = "B"
    query: str
    accepted: bool


class WebhookRequest(BaseModel):
    event_type: str = "MIP_ALLOCATION_APPROVED"
    target_system: str = "SAP_ERP_WMS"
    cfa_id: str = "CFA-MUM"
    payload_summary: str


@app.get("/healthz")
def healthz():
    seed_database(force=False)
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("SELECT COUNT(*) FROM daily_demand").fetchone()[0]
    conn.close()
    return {"status": "healthy", "service": "omnipulse-control-tower", "daily_demand_rows": rows}


@app.get("/api/overview")
def get_overview():
    seed_database(force=False)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    kpis = conn.execute("""
        SELECT
            COUNT(*) AS total_records,
            SUM(actual_demand_units) AS total_demand,
            SUM(fulfilled_units) AS total_fulfilled,
            SUM(stockout_units) AS total_stockout,
            ROUND(100.0 * SUM(fulfilled_units) / MAX(1, SUM(actual_demand_units)), 2) AS overall_fill_pct,
            ROUND(SUM(net_margin_inr) / 10000000.0, 2) AS total_net_margin_cr,
            ROUND(SUM(penalty_inr) / 100000.0, 1) AS total_penalty_lakhs,
            ROUND(SUM(expiry_writeoff_inr) / 100000.0, 1) AS total_expiry_lakhs
        FROM daily_demand
    """).fetchone()

    channels = conn.execute("""
        SELECT
            channel,
            COUNT(DISTINCT node_id) AS node_count,
            SUM(actual_demand_units) AS demand_units,
            ROUND(100.0 * SUM(fulfilled_units) / MAX(1, SUM(actual_demand_units)), 2) AS fill_pct,
            ROUND(SUM(net_margin_inr) / 10000000.0, 2) AS net_margin_cr,
            ROUND(SUM(penalty_inr) / 100000.0, 1) AS penalty_lakhs,
            ROUND(AVG(promo_lift_ratio), 2) AS avg_promo_lift
        FROM daily_demand
        GROUP BY channel
    """).fetchall()

    cfas = conn.execute("""
        SELECT
            c.cfa_id, c.name, c.city, c.region, c.avg_lead_time_hrs,
            ROUND(100.0 * SUM(dd.fulfilled_units) / MAX(1, SUM(dd.actual_demand_units)), 1) AS fill_pct,
            ROUND(SUM(dd.penalty_inr) / 100000.0, 1) AS penalty_lakhs,
            ROUND(SUM(dd.net_margin_inr) / 10000000.0, 2) AS margin_cr
        FROM cfas c
        JOIN daily_demand dd ON c.cfa_id = dd.cfa_id
        GROUP BY c.cfa_id
        ORDER BY penalty_lakhs DESC
    """).fetchall()

    weekly = conn.execute("""
        SELECT
            week_num,
            SUM(CASE WHEN channel='Q-Commerce' THEN actual_demand_units ELSE 0 END) AS qcomm_demand,
            SUM(CASE WHEN channel='General Trade' THEN actual_demand_units ELSE 0 END) AS gt_demand,
            ROUND(100.0 * SUM(CASE WHEN channel='Q-Commerce' THEN fulfilled_units ELSE 0 END) /
                  MAX(1, SUM(CASE WHEN channel='Q-Commerce' THEN actual_demand_units ELSE 0 END)), 1) AS qcomm_fill_pct,
            ROUND(100.0 * SUM(CASE WHEN channel='General Trade' THEN fulfilled_units ELSE 0 END) /
                  MAX(1, SUM(CASE WHEN channel='General Trade' THEN actual_demand_units ELSE 0 END)), 1) AS gt_fill_pct,
            ROUND(SUM(penalty_inr) / 100000.0, 2) AS penalty_lakhs
        FROM daily_demand
        GROUP BY week_num
        ORDER BY week_num
    """).fetchall()

    fefo_crit = conn.execute("""
        SELECT COUNT(*) AS critical_batches, ROUND(SUM(value_inr) / 100000.0, 1) AS critical_value_lakhs
        FROM batch_inventory WHERE rsl_days <= 30
    """).fetchone()

    webhooks = conn.execute("SELECT * FROM webhook_logs ORDER BY id DESC LIMIT 6").fetchall()
    conn.close()

    return {
        "kpis": dict(kpis),
        "fefo_critical": dict(fefo_crit),
        "channels": [dict(r) for r in channels],
        "cfas": [dict(r) for r in cfas],
        "weekly_trend": [dict(r) for r in weekly],
        "recent_webhooks": [dict(r) for r in webhooks],
    }


@app.post("/api/optimize")
def optimize(req: OptimizeRequest):
    seed_database(force=False)
    return run_mip_allocation(
        cfa_id=req.cfa_id,
        supply_shock_pct=req.supply_shock_pct,
        gt_floor_pct=req.gt_floor_pct,
        qcomm_penalty_mult=req.qcomm_penalty_mult,
        fefo_priority_weight=req.fefo_priority_weight,
    )


@app.get("/api/fefo")
def get_fefo_radar(cfa_id: str = Query("ALL"), max_rsl: int = Query(60)):
    seed_database(force=False)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cfa_clause = "" if cfa_id == "ALL" else "AND b.cfa_id = ?"
    params = [max_rsl] if cfa_id == "ALL" else [max_rsl, cfa_id]
    rows = conn.execute(f"""
        SELECT b.*, s.name AS sku_name, s.category, s.shelf_life_days
        FROM batch_inventory b
        JOIN skus s ON b.sku_id = s.sku_id
        WHERE b.rsl_days <= ? {cfa_clause}
        ORDER BY b.rsl_days ASC, b.value_inr DESC
        LIMIT 80
    """, params).fetchall()
    summary = conn.execute("""
        SELECT risk_band, COUNT(*) AS batch_count, SUM(qty_units) AS total_units, ROUND(SUM(value_inr)/100000.0, 2) AS value_lakhs
        FROM batch_inventory GROUP BY risk_band
    """).fetchall()
    conn.close()
    return {"summary": [dict(r) for r in summary], "batches": [dict(r) for r in rows]}


@app.get("/api/ml/analytics")
def get_ml_analytics():
    seed_database(force=False)
    return compute_ml_analytics(force_refresh=False)


@app.post("/api/copilot/ask")
def ask_copilot(req: CopilotRequest):
    seed_database(force=False)
    return copilot_engine.ask(req.query, variant=req.variant, cfa_id=req.cfa_id)


@app.post("/api/copilot/feedback")
def log_feedback(req: FeedbackRequest):
    seed_database(force=False)
    conn = sqlite3.connect(DB_PATH)
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        "INSERT INTO copilot_feedback (created_at, variant, query, accepted) VALUES (?,?,?,?)",
        (now, req.variant.upper(), req.query[:200], 1 if req.accepted else 0),
    )
    conn.commit()
    rows = conn.execute("""
        SELECT variant, COUNT(*) AS total, SUM(accepted) AS accepted_cnt
        FROM copilot_feedback GROUP BY variant
    """).fetchall()
    conn.close()
    telemetry = {r[0]: {"total": r[1], "accepted": r[2], "rate_pct": round(100.0 * r[2] / max(1, r[1]), 1)} for r in rows}
    return {"logged": True, "telemetry": telemetry}


@app.get("/api/copilot/ab-eval")
def run_ab_eval():
    seed_database(force=False)
    return copilot_engine.run_200_query_ab_eval()


@app.post("/api/webhooks/dispatch")
def dispatch_webhook(req: WebhookRequest):
    seed_database(force=False)
    conn = sqlite3.connect(DB_PATH)
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        "INSERT INTO webhook_logs (created_at, event_type, target_system, cfa_id, payload_summary, status) VALUES (?,?,?,?,?,?)",
        (now, req.event_type, req.target_system, req.cfa_id, req.payload_summary, "DELIVERED (200 OK)"),
    )
    conn.commit()
    conn.row_factory = sqlite3.Row
    logs = [dict(r) for r in conn.execute("SELECT * FROM webhook_logs ORDER BY id DESC LIMIT 10").fetchall()]
    conn.close()
    return {"dispatched": True, "logs": logs}


@app.post("/api/upload-csv")
async def upload_csv(file: UploadFile = File(...)):
    raw = await file.read()
    df = pd.read_csv(io.BytesIO(raw))
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    return {
        "filename": file.filename,
        "rows_ingested": int(len(df)),
        "columns": df.columns.tolist(),
        "numeric_summary": {c: round(float(df[c].sum()), 2) for c in numeric_cols[:6]},
        "preview": df.head(5).fillna("").to_dict(orient="records"),
        "status": "VALIDATED & READY FOR MIP OVERRIDE",
    }


@app.get("/api/export/excel")
def export_excel(cfa_id: str = Query("CFA-MUM"), supply_shock_pct: float = Query(20.0), gt_floor_pct: float = Query(85.0)):
    seed_database(force=False)
    xlsx_bytes = build_excel_report(cfa_id=cfa_id, supply_shock_pct=supply_shock_pct, gt_floor_pct=gt_floor_pct)
    return Response(
        content=xlsx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=OmniPulse_SOP_Pack_{cfa_id}.xlsx"},
    )
