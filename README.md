# OmniPulse Control Tower — Indian FMCG Q-Commerce vs. Kirana Allocation & Agentic AI S&OP Platform

[![CI Pipeline](https://github.com/rangeesh0001/omnipulse-fmcg-control-tower/actions/workflows/ci.yml/badge.svg)](https://github.com/rangeesh0001/omnipulse-fmcg-control-tower/actions/workflows/ci.yml)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://python.org)
[![Next.js 15](https://img.shields.io/badge/Next.js-15-000000?logo=nextdotjs&logoColor=white)](https://nextjs.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-Production-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![AWS ECS](https://img.shields.io/badge/AWS-ECS%20Fargate%20%7C%20ECR%20%7C%20RDS%20%7C%20S3-FF9900?logo=amazonaws&logoColor=white)](infra/terraform/main.tf)
[![Jenkins](https://img.shields.io/badge/Jenkins-7--Stage%20CI%2FCD-D24939?logo=jenkins&logoColor=white)](Jenkinsfile)
[![Docker](https://img.shields.io/badge/Docker-Multi--Stage-2496ED?logo=docker&logoColor=white)](docker-compose.yml)

**OmniPulse Control Tower** is an enterprise SaaS **System of Action** built to solve Indian FMCG's most acute 2025–2026 distribution conflict: **allocating finite regional depot (CFA) inventory between 10-minute Quick Commerce dark stores (Blinkit, Zepto, Swiggy Instamart) and ~12 million General Trade (GT) kirana distributors** while preventing FEFO perishable write-offs and Q-Commerce stockout SLA penalties.

Grounded in peer-reviewed research (**IEEE 2025**, **IEEE/ICATC 2024**, **arXiv RL waste literature**), **Economic Times / The Hindu / McKinsey / Gartner / NielsenIQ**, and practitioner S&OP pain points (`r/supplychain`).

---

## Live Enterprise SaaS Control Tower Preview

![OmniPulse Control Tower — Live Command Overview](docs/screenshots/01_command_overview.png)

---

## System Framework & Allocation Flowchart

![OmniPulse Control Tower — Framework & Allocation Flowchart](docs/architecture/omnipulse_framework_flowchart.png)

---

## Core Modules & Capabilities

1. **Multi-Echelon Indian FMCG SQL Warehouse (`156,000` Daily Records):**
   - 5 Metro/Tier-1 CFAs (Mumbai, Delhi NCR, Bengaluru, Chennai, Hyderabad) × 20 realistic Indian FMCG SKUs (Snacks, Dairy/Beverages, Personal Care, Home Care) × 60 Distribution Nodes (**25 Q-Comm Dark Stores + 35 GT Kirana Distributors**) × 130 days + **450 active FEFO batch lots** + **12 verified S&OP policies**.
2. **Joint Margin + Q-Comm SLA + Kirana Floor + FEFO Optimizer (PuLP / SciPy HiGHS):**
   - Solves exact constrained allocation under configurable supply shocks (`5%–35%`), **GT Kirana Equity Protection Floor (`>= 85%`)**, Q-Comm penalty multipliers, and FEFO expiry priority — proving live ₹ weekly net contribution lift vs. Legacy Proportional Split and Naive Q-Comm-First baselines.
3. **FEFO Expiry & Batch Radar:**
   - Flags `CRITICAL (<=30d)` and `WARNING (31–60d)` perishable batches with 1-click ERP/WMS webhook rerouting to high-velocity Q-Commerce dark stores.
4. **ML Stockout Risk, K-Means Clustering, Forecasting & PSI Drift Lab:**
   - **K-Means (`k=5`):** Segments all 60 nodes by velocity, promo elasticity, and stockout exposure.
   - **Classifier Benchmark:** Decision Tree (CART) vs. Linear SVM vs. Random Forest (`@ 0.50` vs. asymmetric cost-tuned **`@ 0.42`** for 6× Q-Comm stockout penalty).
   - **4-Method Demand Forecast Benchmark:** Moving Average, Exponential Smoothing, Seasonal Naive, and Demand-Sensing Blend evaluated on **WMAPE & Bias**.
   - **Automated PSI Model Drift Monitor (`>= 0.20`):** Flags promo/festival regime shift automatically.
5. **Hybrid Grounded Agentic S&OP Copilot + 200-Query Prompt A/B CI Gate:**
   - Read-only **SQL Tool-Use + 12-SOP TF-IDF RAG** (100% zero-key offline in CI/Docker; upgrades seamlessly with `GEMINI_API_KEY`).
   - **200-Query Prompt A/B Guardrail Harness** (`160` in-scope + `40` out-of-scope probes): **Variant B (Safe-Abstain 0.12 floor)** achieves **0.0% hallucination** vs. Variant A baseline — wired as an automated **Jenkins & GitHub Actions deployment blocker**.
6. **Live CSV Upload, 4-Sheet Excel/Power BI Pack & AWS + Jenkins + Docker DevOps:**
   - Downloadable `openpyxl` Excel workbook with live `=SUM`/`=AVERAGE` formulas, live CSV schema validator, multi-stage `Dockerfile` + `docker-compose.yml`, 7-stage declarative `Jenkinsfile`, and AWS Terraform IaC (`ap-south-1` VPC, ECR, ECS Fargate, RDS PostgreSQL 16, S3 Data Lake, CloudWatch).

---

## Product & Research Documentation

- [FMCG Omni-Channel Research Brief (IEEE, arXiv, ET, McKinsey, Reddit)](docs/research/FMCG_OMNICHANNEL_RESEARCH_BRIEF.md)
- [Product Requirements Document (PRD)](docs/pm/PRD.md)
- [RICE-Prioritised User Stories & Acceptance Criteria](docs/pm/USER_STORIES_AND_BACKLOG.md)
- [End-to-End S&OP BPMN Workflow](docs/pm/WORKFLOW_BPMN.md)
- [AWS + Jenkins + Docker Architecture](docs/architecture/AWS_JENKINS_DOCKER_ARCHITECTURE.md)

---

## Quick Start (Local or Docker)

```bash
# 1. Run automated backend, ML, MIP & 200-query Prompt A/B test suite
pip install -r backend/requirements.txt
pytest -v tests/test_omnipulse.py

# 2. Start FastAPI backend (port 8000)
uvicorn backend.api:app --host 127.0.0.1 --port 8000

# 3. Start Next.js Enterprise SaaS frontend (port 3000)
cd frontend && npm install && npm run dev

# Or run full PostgreSQL + FastAPI + Next.js stack in Docker:
docker compose up --build
```

---

## Author
**Rangeesh S.R** — MBA (Lean Operations & Systems), CHRIST University · B.Tech (Honours) AI & Data Science, Anna University  
GitHub: [@rangeesh0001](https://github.com/rangeesh0001)
