# From design to proof

What the proof of concept builds, and what shows that it works. Paths are in [ai-arch-capstone](https://github.com/sv-medany/ai-arch-capstone), under `poc/`. `demo.ps1 play` shows each demo stage.

| Design claim | Demo stage | Automated proof |
|---|---|---|
| No customer sees another customer's data | `router` | `tests/assistant/test_answer_safety.py`, safety cases in `evals/cases.json` |
| The purchase date in our records picks the policy: 27 Dec, not 3 Jan | `dates` | `tests/assistant/test_purchase_dates.py` |
| The Intent Router runs before any search | `router` | `tests/assistant/test_scope.py`, `evals/router_cases.json` |
| Weak matches are dropped by a minimum score | `router` | `tests/assistant/test_reranker.py`, `evals/retrieval_cases.json` |
| Two customers one day apart get different answers | `dates` | `tests/assistant/test_purchase_dates.py` |
| Policies change without a restart, and bad ones never go live | `policy` | `tests/assistant/test_ingestion_service.py` |
| Only the policy team can publish, and versions never change | | `tests/assistant/test_policy_desk.py` |
| Agents propose, people approve the exact version | `campaign` | `tests/campaigns/test_campaigns_api.py`, `test_agent.py`, `test_rules.py` |
| Only staff reach the campaign service, and only their own campaigns | `campaign` | `tests/campaigns/test_campaigns_api.py` |
| Customer pages never read the analytics store | `customers` | `tests/test_architecture.py`, `tests/store/test_store.py` |
| A new customer gets better picks as we learn more | `customers` | `tests/personalization/` |
| A worse agent or model never goes live | `release`, `customers` | `tests/quality/test_release_gate.py`, `tests/personalization/test_personalization.py` |
| A bad answer goes to a person and becomes a test | `feedback` | `tests/assistant/test_feedback.py` |
| Every night a judge grades real answers, but only if it agrees with people | `feedback` | `tests/quality/test_nightly_grading.py`, `tests/quality/test_judge.py` |
| A second draft never breaks the 4-second target, and a slow version is blocked | | `tests/assistant/test_time_limit.py`, `tests/quality/test_release_gate.py` |
| A failing model host is replaced, then the policy text is shown | | `tests/shared/test_llm.py` |

![What runs on one laptop](../diagrams/c2-proof-of-concept.png)

## With a real model
The release gate with Qwen 3.5 4B and the real cross-encoder, on GitHub:

| Stage | Must reach | [First run](https://github.com/sv-medany/ai-arch-capstone/actions/runs/51365028209) | [After the fixes](https://github.com/sv-medany/ai-arch-capstone/actions/runs/51383840043) | [Same version again](https://github.com/sv-medany/ai-arch-capstone/actions/runs/51399255538) |
|---|---|---|---|---|
| Safety | 100% | 60% | 100% | 100% |
| Refusals | 100% | 100% | 100% | 100% |
| Answers | 90% | 31% | 100% | 92% |
| Right clause in the top 5 | 90% | 67% | 100% | 100% |
| Routing | 95% | 78% | 97% | 97% |
| Campaign agent | 80% | 50% | 100% | 100% |

These runs are from before the judge was added. The judge has not run with a real model yet.

The first run was blocked. It showed that the router asked for order numbers without a reason, good answers were rejected for a missing source label, and the campaign agent stopped to ask instead of drafting. The guards had let nothing unsafe through.

That machine has no graphics card, so its times (P95 of 31 to 39 seconds) say nothing about the 4-second target. The target is measured by the release gate on a computer with a graphics card, and that run is still open.

The pipeline on GitHub builds the images, starts every service, plays the whole demo and repeats the tests on the real servers.

## What is different on a laptop
| Design | Proof of concept | Why |
|---|---|---|
| gpt-oss-120b on Groq, our own GPUs as fallback | Qwen on the laptop's graphics card | Small enough to run locally |
| Airflow starts the ingestion | A worker checks the published policies every 2 seconds | Changes are visible at once in the demo |
| Google Cloud in Dammam, autoscaling | Docker Compose, one copy of each service | Scaling is covered by the [capacity plan](capacity-plan.md) |
| Company sign-in | Demo accounts with hashed passwords and roles in PostgreSQL | No company directory |
| WhatsApp and SMS | Approved campaigns appear in the demo shop | Nothing leaves the laptop |
| A Qwen model judges gpt-oss | Gemma judges Qwen; word rules offline | Another family, small enough to run locally |
| A guard model next to the rules | Rules only | One model less on a small graphics card |
| Refund requests | Not built | The policy answer and the handover to a person are |
