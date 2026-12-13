# End-to-End S&OP Omni-Channel Allocation Workflow (BPMN)

```mermaid
flowchart LR
    A["Daily POS & Secondary Sales Sync\n(Blinkit / Zepto / Instamart + GT Distributors)"] --> B["SQL Warehouse\n(150K+ Rows: 5 CFAs, 20 SKUs, 60 Nodes)"]
    B --> C["ML Sensing Engine\n(K-Means + RF @ 0.42 + PSI Drift)"]
    C --> D{"Stockout Risk >= 0.42\nor FEFO RSL <= 45d\nor PSI >= 0.20?"}
    D -- No --> E["Standard Automated Replenishment"]
    D -- Yes --> F["PuLP MIP Allocation Optimizer\n(Max Net Margin - Penalties - Waste\ns.t. GT Kirana Floor >= 85%)"]
    F --> G["Agentic S&OP Copilot\n(Live SQL + 12 SOPs + Safe-Abstain)"]
    G --> H{"Planner Approves\nReallocation?"}
    H -- Adjust Sliders --> F
    H -- Approve --> I["Webhook Dispatch to ERP / CFA\n+ Excel/Power BI Pack Export"]
```

## Role Swimlanes
- **Supply Chain Planner:** Reviews exception alerts, adjusts GT floor / penalty weights, runs PuLP MIP scenarios, dispatches allocation webhooks.
- **Commercial / S&OP Head:** Audits promo-lift vs. cannibalization trade-offs via Copilot, approves margin-protective allocations, downloads Excel S&OP pack.
- **AI / Data Engineer:** Tracks PSI drift (`>= 0.20`), runs 200-query Prompt A/B evals, monitors Jenkins CI/CD quality gates and AWS ECS health.
