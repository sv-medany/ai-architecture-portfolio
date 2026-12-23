# The demo

`.\demo.ps1 play` uses the system from outside, through the same APIs as the web pages. Each stage explains itself, prints PASS or FAIL, and names the automated test behind it.

| Stage | What it shows | Tests behind it |
|---|---|---|
| `system` | Every service answers | |
| `dates` | Bought 20 Dec: last day 27 Dec, not 3 Jan. A claimed date changes nothing, in English or Arabic | `test_purchase_dates.py`, 7 eval cases |
| `router` | Off-topic questions get a fixed reply and never reach the search. Weak matches are dropped | `test_scope.py`, `evals/router_cases.json` |
| `policy` | A policy changes while customers chat. A poisoned and an incomplete document are refused | `test_ingestion_service.py`, `test_ingestion.py` |
| `campaign` | Noura builds a campaign, Layla approves, the shop changes its prices | `test_campaigns_api.py`, `evals/campaign_cases.json` |
| `customers` | A new visitor climbs from best sellers to personal choices. Airflow runs the nightly job | `tests/personalization/` |
| `feedback` | A thumbs down goes to the policy team and becomes a test. Airflow runs the nightly judge | `test_feedback.py`, `test_nightly_grading.py` |
| `release` | A worse version of the agent is blocked | `test_release_gate.py` |
