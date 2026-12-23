import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DemoSettings:
    assistant: str = os.getenv("DEMO_ASSISTANT", "http://127.0.0.1:8000")
    campaigns: str = os.getenv("DEMO_CAMPAIGNS", "http://127.0.0.1:8001")
    store: str = os.getenv("DEMO_STORE", "http://127.0.0.1:8080")
    airflow: str = os.getenv("DEMO_AIRFLOW", "http://127.0.0.1:8088")
    policies: Path = Path(os.getenv("SANAD_POLICIES", "data/policies"))
    password: str = os.getenv("SANAD_DEMO_PASSWORD", "sanad-demo")
    offline: bool = os.getenv("SANAD_MODE", "ollama") == "offline"
