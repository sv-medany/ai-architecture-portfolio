# Sanad (سند): AI architecture portfolio

Sanad is an AI platform for a fictional Saudi online store. It answers return and refund questions in Arabic and English, personalizes the home page, and helps category managers build campaigns.

## Deliverables
| Deliverable | Where |
|---|---|
| Architecture document, 8 pages, sections A to E | [capstone/architecture-document.pdf](capstone/architecture-document.pdf) |
| Walkthrough slides, 11 slides with the title and closing slide | [capstone/walkthrough-slides.pdf](capstone/walkthrough-slides.pdf), or [PowerPoint with the demo inside](capstone/walkthrough-slides.pptx) |
| Editable diagrams, `.drawio` with PNG and SVG | [diagrams/](diagrams/): [C1 Context](diagrams/c1-context.png), [C2 Deployment](diagrams/c2-deployment.png), [C3 Dual Path](diagrams/c3-assistant-dual-path.png) |
| Runnable proof of concept, with 84 eval cases | [poc/](poc/) |
| Demo video, 4:57 | [poc/demo-video.mp4](poc/demo-video.mp4) ([download](https://github.com/sv-medany/ai-architecture-portfolio/raw/main/poc/demo-video.mp4)) |

## Section by section

| Handbook section | Read | Diagrams |
|---|---|---|
| A. Framing, governance, ADRs | [docs/a-framing.md](docs/a-framing.md), [adr/](adr/) | |
| B. Architecture | [docs/b-architecture.md](docs/b-architecture.md) | [C1](diagrams/c1-context.png), [C2](diagrams/c2-deployment.png), [C3 dual path](diagrams/c3-assistant-dual-path.png) |
| C. Data, context, capacity | [docs/c-data-and-capacity.md](docs/c-data-and-capacity.md), [capacity plan](docs/capacity-plan.md) | [Autoscaling](diagrams/c2-autoscaling.png), [failover](diagrams/seq-4-model-failover.png) |
| D. Security, evals, feedback | [docs/d-security-and-evals.md](docs/d-security-and-evals.md) | [Return question](diagrams/seq-1-return-question.png), [policy change](diagrams/seq-6-policy-change.png), [release gate](diagrams/c3-release-gate.png) |
| E. Agent hooks | [docs/e-agent-hooks.md](docs/e-agent-hooks.md) | [Campaign agent](diagrams/seq-2-campaign-agent.png), [refund request](diagrams/seq-3-refund-request.png) |
| Proof of concept | [poc/](poc/), [design claims and the tests that prove them](docs/poc-evidence.md) | [What runs on the laptop](diagrams/c2-proof-of-concept.png) |

All diagrams, with editable draw.io files, are in [diagrams/](diagrams/).

## See it run
You need [Docker Desktop](https://www.docker.com/products/docker-desktop/). This starts everything without downloading a model:
```
cd poc
powershell -ExecutionPolicy Bypass -File demo.ps1 up -Offline
powershell -ExecutionPolicy Bypass -File demo.ps1 play
```
To use real local models, install [Ollama](https://ollama.com/download), run `ollama pull qwen3.5:4b`, `ollama pull qwen3-embedding:0.6b` and `ollama pull gemma3:4b`, and leave out `-Offline`.

The code was built in [ai-arch-capstone](https://github.com/sv-medany/ai-arch-capstone). Its pull requests and automated checks are there; `poc/` holds the same code.

## Rebuild
- `python scripts/sizing.py` prints every capacity number
- `python scripts/build_document.py` rebuilds the PDF from sections A to E

Earlier work: [mini-assignment 1](mini-assignments/01-marketing-ai-automation/).
