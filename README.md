# Sanad (سند)

AI Architecture Design capstone, Mostafa Elmedany, December 2026. Instructor: Eng. Sameh Amin.

Sanad is an AI platform for a fictional Saudi online store. It answers return questions in Arabic and English, personalizes the home page and helps managers build campaigns.

| Deliverable | File |
|---|---|
| Architecture document, sections A to E | [capstone/architecture-document.pdf](capstone/architecture-document.pdf) |
| Walkthrough slides | [capstone/walkthrough-slides.pdf](capstone/walkthrough-slides.pdf), [PowerPoint with the video](capstone/walkthrough-slides.pptx) |
| Diagrams, editable `.drawio` with PNG and SVG | [C1 Context](diagrams/c1-context.png), [C2 Deployment](diagrams/c2-deployment.png), [C3 Dual Path](diagrams/c3-assistant-dual-path.png) |
| Demo video, 4:57 | [capstone/demo-video.mp4](capstone/demo-video.mp4) ([download](https://github.com/sv-medany/ai-architecture-portfolio/raw/main/capstone/demo-video.mp4)) |
| Runnable PoC with 84 eval cases | [Code repository](https://github.com/sv-medany/ai-arch-capstone), [how to run it](poc/README.md) |

## Repository structure
- `capstone/`: the architecture document, slides and demo video
- `diagrams/`: C1, C2 Deployment and C3 Dual Path, plus [more views and six sequence diagrams](diagrams/README.md), all with source files
- `docs/`: sections [A](docs/a-framing.md), [B](docs/b-architecture.md), [C](docs/c-data-and-capacity.md), [D](docs/d-security-and-evals.md) and [E](docs/e-agent-hooks.md) of the document, as text
- `adr/`: Architecture Decision Records
- `poc/`: link to the code and how to run it
- `mini-assignments/`: short design assignments
  - [01-marketing-ai-automation](mini-assignments/01-marketing-ai-automation/): Marketing automation with AI & agents
