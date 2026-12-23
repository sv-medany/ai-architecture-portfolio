# Diagrams

Each diagram has an editable `.drawio` file plus an SVG and a PNG. Component names are the same in every view.
Orange is new, purple is a Phase 2 agent, white already exists.

| Diagram | Shows |
|---|---|
| `c1-context` | Who uses Sanad, which systems it depends on, and the Saudi data border |
| `c2-deployment` | Every service, how many copies run, and where. Serving (OLTP) and analytics (OLAP) are kept apart |
| `c2-proof-of-concept` | What runs on one laptop, its networks, and what differs from the design |
| `c2-autoscaling` | What makes each part grow, and what happens when it cannot |
| `c3-assistant-dual-path` | Policy ingestion and customer answers |
| `c3-personalization` | Nightly training and the home page |
| `c3-campaign-agent` | The category managers' agent, its tools and approvals |
| `c3-release-gate` | How a version of the agents is tested, kept, released or blocked |
| `c3-refund-request` | How a refund request reaches a person |
| `seq-1-return-question` | A two-turn return question |
| `seq-2-campaign-agent` | Building and approving a campaign over several turns |
| `seq-3-refund-request` | A refund request, approved or declined |
| `seq-4-model-failover` | What customers see when Groq fails |
| `seq-5-home-page` | A personal home page |
| `seq-6-policy-change` | A policy changes, and two customers get different answers |
