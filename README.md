# Sanad (سند): AI architecture portfolio

Sanad is an AI platform for a fictional Saudi online store. It answers return and refund questions in Arabic and English, personalizes the home page, and helps category managers build campaigns.

**Start here:** [architecture document (PDF)](capstone/architecture-document.pdf)

| Handbook section | Read | Diagrams |
|---|---|---|
| A. Framing, governance, ADRs | [docs/a-framing.md](docs/a-framing.md), [adr/](adr/) | |
| B. Architecture | [docs/b-architecture.md](docs/b-architecture.md) | [C1](diagrams/c1-context.png), [C2](diagrams/c2-containers.png), [C3 dual path](diagrams/c3-assistant-dual-path.png) |
| C. Data, context, capacity | [docs/c-data-and-capacity.md](docs/c-data-and-capacity.md), [capacity plan](docs/capacity-plan.md) | [Autoscaling](diagrams/c2-autoscaling.png), [failover](diagrams/seq-4-model-failover.png) |
| D. Security, evals, feedback | [docs/d-security-and-evals.md](docs/d-security-and-evals.md) | [Return question](diagrams/seq-1-return-question.png), [policy change](diagrams/seq-6-policy-change.png), [release gate](diagrams/c3-release-gate.png) |
| E. Agent hooks | [docs/e-agent-hooks.md](docs/e-agent-hooks.md) | [Campaign agent](diagrams/seq-2-campaign-agent.png), [refund request](diagrams/seq-3-refund-request.png) |
| Proof of concept | [ai-arch-capstone](https://github.com/sv-medany/ai-arch-capstone), [docs/poc-evidence.md](docs/poc-evidence.md) | [What runs on the laptop](diagrams/c2-proof-of-concept.png) |

All diagrams, with editable draw.io files, are in [diagrams/](diagrams/).

## See it run
- [Walkthrough slides (PDF)](capstone/walkthrough-slides.pdf)
- [From design to proof](docs/poc-evidence.md): what is built, and which test proves it
- Demo video: link to be added

## Rebuild
- `python scripts/sizing.py` prints every capacity number
- `python scripts/build_document.py` rebuilds the PDF from sections A to E

Earlier work: [mini-assignment 1](mini-assignments/01-marketing-ai-automation/).
