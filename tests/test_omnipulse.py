"""
End-to-End Automated Test Suite & CI/CD Quality Gates (Pytest).
Enforces:
1. 156,000+ SQL multi-echelon records seeded cleanly.
2. PuLP MIP Optimizer beats proportional baseline & holds GT Kirana protection floor >= 85%.
3. Cost-tuned Random Forest (@ 0.42) beats default recall & PSI Drift detects surge shift >= 0.20.
4. 200-Query Prompt A/B Guardrail Gate: Variant B Hallucination Rate == 0.0%.
5. FastAPI REST endpoints, Webhook dispatch, and multi-sheet Excel export work end-to-end.
"""
from fastapi.testclient import TestClient
from backend.seed_data import seed_database
from backend.optimizer import run_mip_allocation
from backend.ml_engine import compute_ml_analytics
from backend.copilot import copilot_engine
from backend.api import app


def test_01_sql_warehouse_scale():
    info = seed_database(force=False)
    assert info["daily_demand_rows"] >= 150000


def test_02_pulp_mip_beats_proportional_and_protects_kirana_floor():
    res = run_mip_allocation(cfa_id="CFA-MUM", supply_shock_pct=20.0, gt_floor_pct=85.0, qcomm_penalty_mult=1.2)
    assert res["solver_status"] == "Optimal"
    assert res["mip_optimized"]["gt_fill_pct"] >= 84.5
    assert res["lift_vs_proportional_inr"] > 0
    assert res["gt_fill_protected_vs_qfirst_pp"] >= 10.0

    # Also verify penalty-reduction mode when GT floor allows shifting surplus to high-penalty dark stores
    res_pen = run_mip_allocation(cfa_id="CFA-MUM", supply_shock_pct=20.0, gt_floor_pct=75.0, qcomm_penalty_mult=1.5)
    assert res_pen["penalty_avoided_vs_proportional_inr"] > 0


def test_03_ml_benchmarks_and_psi_drift_detection():
    ml = compute_ml_analytics(force_refresh=True)
    assert len(ml["kmeans_clusters"]) == 5
    assert len(ml["classifier_benchmarks"]) == 4
    rf_tuned = [m for m in ml["classifier_benchmarks"] if m["selected"]][0]
    rf_050 = [m for m in ml["classifier_benchmarks"] if m["threshold"] == 0.50 and "Random Forest" in m["model"]][0]
    assert rf_tuned["recall_pct"] > rf_050["recall_pct"]
    assert rf_tuned["recall_pct"] >= 85.0
    assert rf_tuned["asymmetric_cost_index"] < rf_050["asymmetric_cost_index"]
    assert ml["drift_alert_active"] is True
    assert any(f["psi"] >= 0.20 for f in ml["psi_drift_features"])


def test_04_200_query_prompt_ab_zero_hallucination_ci_gate():
    ev = copilot_engine.run_200_query_ab_eval()
    assert ev["benchmark_size"] == 200
    assert ev["variant_b"]["hallucination_rate_pct"] == 0.0
    assert ev["variant_b"]["oos_safe_abstains"] == 40
    assert ev["variant_a"]["hallucination_rate_pct"] > 0.0
    assert ev["ci_deploy_gate"] == "PASS"


def test_05_fastapi_endpoints_webhooks_and_excel_export():
    client = TestClient(app)
    r_h = client.get("/healthz")
    assert r_h.status_code == 200 and r_h.json()["daily_demand_rows"] >= 150000

    r_ov = client.get("/api/overview")
    assert r_ov.status_code == 200 and len(r_ov.json()["cfas"]) == 5

    r_wh = client.post("/api/webhooks/dispatch", json={
        "event_type": "CI_TEST_ALLOCATION",
        "target_system": "SAP_WMS",
        "cfa_id": "CFA-MUM",
        "payload_summary": "Verified MIP dispatch from pytest"
    })
    assert r_wh.status_code == 200 and r_wh.json()["dispatched"] is True

    r_xlsx = client.get("/api/export/excel?cfa_id=CFA-MUM")
    assert r_xlsx.status_code == 200
    assert len(r_xlsx.content) > 5000
