# Proof of concept

The code is in its own repository: **[github.com/sv-medany/ai-arch-capstone](https://github.com/sv-medany/ai-arch-capstone)**

- **Demo video:** [4:57](../capstone/demo-video.mp4) ([download](https://github.com/sv-medany/ai-architecture-portfolio/raw/main/capstone/demo-video.mp4))
- **Eval cases:** 84, in [poc/evals](https://github.com/sv-medany/ai-arch-capstone/tree/main/poc/evals)

## Run it
You need Windows PowerShell and [Docker Desktop](https://www.docker.com/products/docker-desktop/). No API key, model or graphics card is needed.
```
git clone https://github.com/sv-medany/ai-arch-capstone
cd ai-arch-capstone/poc
powershell -ExecutionPolicy Bypass -File demo.ps1 up -Offline
powershell -ExecutionPolicy Bypass -File demo.ps1 play
```
Offline, simple rules stand in for the models. The video was recorded the same way. The code repository explains how to use local Qwen models, and how to start it on Mac or Linux.
