# Cloud, Container & CI/CD Architecture (AWS + Jenkins + Docker + Git)

```mermaid
flowchart TD
    Dev["Git / GitHub\n(rangeesh0001/omnipulse-fmcg-control-tower)"] --> CI["Jenkins Pipeline (Jenkinsfile)\n+ GitHub Actions CI"]
    subgraph Pipeline["Automated Quality & AI Gates"]
        CI --> S1["1. Lint & Typecheck\n(Ruff + TypeScript)"]
        S1 --> S2["2. Backend & ML Tests\n(Pytest: SQL + PuLP MIP + RF Recall)"]
        S2 --> S3["3. 200-Query Prompt A/B Gate\n(Block deploy if Hallucination > 0%)"]
        S3 --> S4["4. Multi-Stage Docker Build\n(backend + frontend)"]
    end
    S4 --> ECR["Amazon ECR\n(Container Registry)"]
    ECR --> ECS["Amazon ECS Fargate\n(Backend FastAPI + Frontend Next.js)"]
    ALB["Application Load Balancer\n(HTTPS + /healthz)"] --> ECS
    ECS --> RDS["Amazon RDS PostgreSQL 16\n(Multi-Echelon Operational DB)"]
    ECS --> S3B["Amazon S3 Data Lake\n(CSV Uploads + Excel/Power BI Exports)"]
    ECS --> CW["Amazon CloudWatch\n(Logs, Latency & PSI Drift Alarms)"]
```

## Infrastructure as Code (`infra/terraform/`)
- `infra/terraform/main.tf` — VPC (2 AZs, public/private subnets), ECR repositories, ECS Fargate Cluster & Task Definitions, ALB, RDS PostgreSQL 16, S3 bucket (encrypted, versioned), and CloudWatch metric alarms.
- `Jenkinsfile` — Full declarative CI/CD pipeline enforcing ML Recall (`>= 90%`) and Copilot Variant B Hallucination (`== 0%`) quality gates before pushing images to ECR and rolling out to ECS Fargate.
- `docker-compose.yml` — One-command local multi-container orchestration (`db` Postgres 16 + `backend` FastAPI + `frontend` Next.js).
