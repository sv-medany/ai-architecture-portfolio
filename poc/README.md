# Sanad proof of concept

Everything runs on one laptop with Docker Compose. `demo.ps1` is the only script you need.

**Demo video:** [demo-video.mp4](demo-video.mp4), 4:57 ([download](https://github.com/sv-medany/ai-architecture-portfolio/raw/main/poc/demo-video.mp4)). It is recorded in offline mode, so word rules stand in for the models and Sanad shows the policy text itself.

**Eval cases:** 84 in [evals/](evals/): 24 conversations, 36 routing questions, 18 searches and 6 campaigns, plus 30 labelled answers that check the judge. `python -m sanad.quality.run` runs them and prints the scores.

| Command | What it does |
|---|---|
| `.\demo.ps1 up` | Builds the images, checks the models and starts everything |
| `.\demo.ps1 play` | Plays the [demo](demo/README.md), one Enter per stage. `play dates router` plays only those |
| `.\demo.ps1 check` | Plays the demo without stopping, then runs all automated tests |
| `.\demo.ps1 publish my-policy.md` | Publishes a policy from the terminal. The policy desk does the same with a sign-in |
| `.\demo.ps1 withdraw my-policy.md` | Takes it away again |
| `.\demo.ps1 status`, `logs`, `down` | Look, read, stop |
| `.\demo.ps1 reset` | Stops and deletes all data |

If Windows refuses to run it, start it with `powershell -ExecutionPolicy Bypass -File demo.ps1 up`.

On Mac or Linux without PowerShell: copy `.env.example` to `.env`, then run `docker compose up -d --build --wait`, `docker compose run --rm history` and `docker compose run --rm demo`.

## Pages
| Page | Address | Sign in |
|---|---|---|
| Shop | http://localhost:8080 | Choose a customer at the top |
| Customer groups | http://localhost:8080/customers.html | |
| Every service, up or down | http://localhost:8080/system.html | |
| Staff portal | http://localhost:8001 | `noura` (electronics), `faisal` (grocery) or `layla` (marketing lead). Password: `sanad-demo` |
| Customer assistant | http://localhost:8000 | |
| Policy desk: upload a document, watch the pipeline | http://localhost:8000/desk | `mona` (policy team). Password: `sanad-demo` |
| Airflow | http://localhost:8088 | |
| MLflow | http://localhost:5000 | |

## What runs
| Service | Job | From the design |
|---|---|---|
| `assistant` | Guards, Intent Router, search, answers | Customer assistant |
| `ingestion-worker` | Watches the policy documents, builds and tests a new index | Offline path |
| `campaigns` | Campaign agent and staff portal | Campaign Service |
| `personalization` | Recommendations for the shop | Recommendation Service |
| `event-worker` | Reads shop events and stores them | Customer data platform |
| `store` | Demo shop | The store's own website |
| `postgres` | Chats, staff, campaigns. One database and one user per service | PostgreSQL |
| `qdrant` | Policy clauses, customer and product vectors | Vector Index |
| `kafka` | Shop events | Event Stream |
| `clickhouse` | Customer history for analytics | Customer Store |
| `redis` | Segments and lists for the shop | Feature Store |
| `airflow` | The nightly jobs: personalization, and grading of real answers | Orchestrator |
| `mlflow` | Every tested agent version and its scores | Registry |

Without the models it needs about 4 GB of memory. Ollama runs on Windows itself, so it can use the graphics card. If it is not installed, `compose.gpu.yaml` runs it in Docker.

## One question, step by step
1. **Input Guard** stops attacks and hides personal data.
2. **Intent Router** picks a road: policy, order, small talk or out of scope. Rules catch what is certain and Qwen decides the rest. Below 0.6 confidence Sanad asks back, unless the rules see the same road. Nothing is searched before this step.
3. **Order Tool** reads the customer's own orders. Only its purchase date picks the policy version. Dates that the customer types are hidden from the model.
4. **Search** combines vectors and exact words, among the clauses that were in force on that date.
5. **Cross-encoder** (`bge-reranker-v2-m3`) scores each clause from 0 to 1. Below the minimum for this model (0.15) it is dropped, and with nothing left Sanad says it doesn't know.
6. **Qwen** writes the answer from those clauses only.
7. **Output Guard** checks the source, the dates and the number of days. A rejected draft gets one more try, with the reason. After that the customer sees the policy text itself. If a second draft would break the 4-second target, the customer gets the policy text right away.

## A new customer
| What we know | What the shop shows |
|---|---|
| Fewer than 3 actions | What sells best |
| 3 actions or more | What the customer's segment likes |
| 10 actions, an order, and one nightly run | What the two-tower model chooses |

The segments are new, regular, loyal and at risk. The nightly job sets them, builds the lists and trains the model. A model goes live only if it beats the best-seller list and the last model on days it has never seen.

## Agent versions and the release gate
A version is the models, the prompts, the tools, the minimum scores and the policies together. Change one and it gets a new number.

```
docker compose run --rm demo python -m sanad.quality.run
docker compose run --rm demo python -m sanad.quality.run --history
```

A version is released only if every safety case passes, each stage reaches its minimum, nothing got worse since the last released version, and P95 stays under 4 seconds (`SANAD_ANSWER_SECONDS`). Routing must reach 95% with real models. Offline, word rules replace the router, so the minimum there is 70%. The report names what changed and why it was blocked.

**The judge.** A model from another family (`gemma3:4b`) reads each answer next to its evidence and says whether it is supported and correct. It doesn't know which version wrote it, and it runs after all answers are timed. First it must agree with the 30 labelled answers in `evals/judge_cases.json`: Cohen's kappa of 0.6 or more, separately for Arabic and English. If it agrees less, its scores are left out. Offline, word rules stand in for it: they compare numbers, sources and conditions, and pass the same agreement check (0.71 to 1.00). The labels were written together with the cases; a second person should still confirm them. The cases are in [evals/](evals/).

## When an answer is bad
1. A customer clicks 👎, or the nightly judge gives a low score.
2. The answer waits on the policy desk under **Answers to review**, next to the evidence it was based on.
3. The policy team names the cause, the clause with the right answer and a word the answer must mention.
4. The question joins the tests in `data/golden`. The release gate asks it for every later version.

Airflow runs `nightly_grading` at 03:37 in Riyadh. The judge must first agree with people, then it reads 5% of the last day's answers. If fewer than 95% of the week's graded answers are supported, the last step turns red. To read more, start it by hand and change `share`.

## Code
| Package | Deployed alone? | Can it change anything? |
|---|---|---|
| `sanad/assistant/` | Yes | No |
| `sanad/campaigns/` | Yes | Saves drafts only; people approve |
| `sanad/personalization/` | Yes | Segments, lists and models |
| `sanad/store/` | Yes | No |
| `sanad/quality/` | Runs in the pipeline | The registry |
| `sanad/shared/` | Used by all | - |

The services never import each other. They talk over HTTP.

| Layer | Job | May import |
|---|---|---|
| `domain/` | Business rules, abstract repositories and ports | `domain`, `shared` |
| `services/` | Service layer: one class per use case | `domain`, `shared` |
| `adapters/` | SQL, Kafka, Qdrant, ranking, tools | `domain`, `shared` |
| `api/` | `routes/`, `controllers/`, `schemas.py`, `views/` | Any layer; routes only call controllers |

`tests/test_architecture.py` fails the build when one of these rules is broken, or when a class uses the private part of another.

| Pattern | Where | Why |
|---|---|---|
| Ports and adapters | Abstract classes in `domain/ports.py` and `shared/llm/ports.py` | A new model or vendor is one new class, such as `HashEmbedder(Embedder)` |
| Repository | Abstract in `domain/repositories.py`, SQL in `adapters/persistence/` | Services never see SQL |
| Factory | `shared/llm/factory.py`, `adapters/ranking/factory.py` | Matching models from one setting |
| Gateway with circuit breaker | `shared/llm/gateway.py` | A sick host is left alone for a minute |
| Composition root | `bootstrap.py` in each service | The only file that connects everything |

## Develop without Docker
Needs Python 3.11 or newer. Data stays in memory.

```
python -m venv .venv
.venv\Scripts\activate
pip install -e . -r requirements-dev.txt
pytest
python -m sanad.quality.run
uvicorn --factory sanad.assistant.api.app:create_app
```

Set `SANAD_MODE=offline` to work without models. All settings are in `src/sanad/shared/config.py`.

## Limits
- All data is made up, including the shop history. The model scores say nothing about a real shop.
- Refund requests are designed but not built. Sanad explains the policy and offers a support agent.
- The demo shop has no real customer sign-in, and Airflow and MLflow have no password. Every port is open to this computer only.
- One copy of each service. The [capacity plan](https://github.com/sv-medany/ai-architecture-portfolio/blob/main/docs/capacity-plan.md) covers scaling.
