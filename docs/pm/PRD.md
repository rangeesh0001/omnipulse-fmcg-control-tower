# Product Requirements Document (PRD): OmniPulse Control Tower v1.0

**Product Manager:** Rangeesh S.R  
**Target Users:** National Supply Chain Planners, Regional CFA Allocation Managers, S&OP / Commercial Heads (Indian FMCG)  
**Delivery Form:** Production Web SaaS Control Tower (Next.js/React + FastAPI + SQLite/PostgreSQL + Docker + Jenkins + AWS ECS IaC)

---

## 1. Objectives & North Star Metrics

| Metric Category | Metric | Baseline (Unoptimized Heuristic) | OmniPulse v1.0 Target |
| :--- | :--- | :---: | :---: |
| **North Star** | Weekly Net Contribution (after Q-comm penalties & expiry write-offs) | Proportional / Q-comm-first heuristic | **+6% to +12% Net Margin Lift** |
| **Q-Commerce SLA** | Dark-Store Fill Rate (Blinkit, Zepto, Instamart) | ~82%–86% during surges | **≥ 93.0%** |
| **General Trade Equity** | GT Kirana Distributor Fill-Rate Protection Floor | Drops below 75% during shortages | **Hard Floor ≥ 85.0% (configurable)** |
| **Perishables / FEFO** | Expiry-at-Risk Inventory Write-Off Rate (<45 days shelf life) | ~4.5%–6.0% of short-shelf stock | **≤ 2.0% via FEFO Rerouting** |
| **ML Reliability** | Stockout Risk Recall (Asymmetric Cost-Tuned @ 0.42) | ~84% default 0.50 threshold | **≥ 90% Recall + PSI Drift Alert (≥0.20)** |
| **GenAI Safety** | S&OP Copilot Groundedness & Hallucination Rate (200-query A/B) | Variant A: ~10–15% hallucination | **Variant B: 0% Hallucination (Safe-Abstain)** |

---

## 2. Core Modules & Functional Requirements

1. **Command Overview:** Executive KPIs across 5 Metro/Tier-1 CFAs (Mumbai, Delhi NCR, Bengaluru, Chennai, Hyderabad), 20 Indian FMCG SKUs, 25 Q-Comm Dark Stores, and 35 GT Distributors (~150K+ daily SQL records), channel split charts, and live alert feed.
2. **Joint Margin + SLA + FEFO MIP Optimizer (PuLP):**
   - Live policy sliders: **GT Kirana Protection Floor (`70%–95%`)**, **Q-Comm Stockout Penalty Multiplier (`0.5×–2.0×`)**, **Supply Shock Scenario (`0%–35%` CFA shortage)**, and **FEFO Priority Weight**.
   - Computes optimal SKU-to-node allocations and displays exact ₹ Net Contribution delta vs. Naive Proportional and Q-Comm-First baselines.
3. **FEFO Expiry & Batch Radar:** Tracks batch-level Remaining Shelf Life (`RSL`) across CFAs and dark stores, flagging **Critical (<30d)** and **Warning (30–60d)** lots with 1-click FEFO transfer / markdown actions.
4. **ML Risk, Forecasting & PSI Drift Lab:**
   - **K-Means (5 clusters):** Segments 60 distribution nodes by velocity, promo elasticity, and stockout risk.
   - **Classifier Benchmark:** Compares **Decision Tree (CART)**, **Linear SVM**, and **Random Forest** (default `0.50` vs. cost-tuned `0.42`).
   - **Forecast Benchmark:** 4 forecasting methods evaluated via **WMAPE & Bias** across a 26-week holdout window.
   - **PSI Drift Monitor:** Compares baseline vs. surge-window feature distributions (`alert >= 0.20`).
5. **Hybrid Grounded Agentic S&OP Copilot + Prompt A/B Lab:**
   - Executes live SQL analytics + Policy RAG over 12 verified FMCG SOPs (works 100% offline/zero-key, upgrades to Gemini when `GEMINI_API_KEY` is configured).
   - Built-in **Variant B (Safe-Abstain 0.12 floor)** vs. **Variant A (Baseline)** toggle, thumbs-up/down telemetry, **200-Query Automated Eval Runner**, and **Webhook Escalation Dispatch**.
6. **Live CSV Upload & Executive Exports:** Upload custom demand/inventory CSVs and download a multi-sheet **Power BI / Excel `.xlsx` Executive Workbook** with live formulas (`SUM`, `AVERAGE`, variance tabs).

---

## 3. Non-Functional & DevOps Requirements
- **API Latency:** `< 250ms` for dashboard/SQL queries, `< 1.5s` for PuLP MIP optimization runs.
- **Zero-Key Reproducibility:** Full stack builds, tests, and runs cleanly without external API keys.
- **Cloud & CI/CD:** Multi-stage Dockerfiles (`backend`, `frontend`), `docker-compose.yml`, declarative `Jenkinsfile` (Build → Test → ML/Prompt A/B Gate → ECR → ECS Fargate), Terraform AWS IaC (`VPC`, `ECS`, `ECR`, `RDS`, `S3`, `CloudWatch`), and live green GitHub Actions CI.
