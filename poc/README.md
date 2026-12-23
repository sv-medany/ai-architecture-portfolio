# Proof of concept

The code lives in its own repository: **[ai-arch-capstone](https://github.com/sv-medany/ai-arch-capstone)**

One command starts the whole system on a laptop with Docker, with local Qwen models or without any model:
- **Customer assistant:** policy questions, order status and follow-ups in Arabic and English
- **Campaign agent and staff portal:** a manager builds a campaign over several turns; people approve it and the shop shows it
- **Personalization:** shop events through Kafka to ClickHouse, a nightly Airflow job, segments and a two-tower model
- **Release gate:** every agent version and its scores are kept in MLflow

Setup and commands: [README](https://github.com/sv-medany/ai-arch-capstone/blob/main/poc/README.md). The demo: [demo/README](https://github.com/sv-medany/ai-arch-capstone/blob/main/poc/demo/README.md).

**Demo video:** link to be added
