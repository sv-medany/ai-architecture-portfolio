"""Settings, read from environment variables. Defaults suit an 8 GB graphics card and need no server."""
import os
from dataclasses import dataclass, field
from pathlib import Path


def env(name: str, default: str):
    return field(default_factory=lambda: os.getenv(name, default))


@dataclass(frozen=True)
class Settings:
    mode: str = env("SANAD_MODE", "ollama")                       # ollama or offline
    ollama_url: str = env("SANAD_OLLAMA_URL", "http://127.0.0.1:11434")
    chat_model: str = env("SANAD_CHAT_MODEL", "qwen3.5:4b")
    judge_model: str = env("SANAD_JUDGE_MODEL", "gemma3:4b")      # another family than the chat model; empty means no judge
    embedding_model: str = env("SANAD_EMBEDDING_MODEL", "qwen3-embedding:0.6b")
    model_timeout: float = field(default_factory=lambda: float(os.getenv("SANAD_MODEL_TIMEOUT", "60")))   # seconds
    reranker_model: str = env("SANAD_RERANKER_MODEL", "BAAI/bge-reranker-v2-m3-int8")
    minimum_confidence: float = field(default_factory=lambda: float(os.getenv("SANAD_MIN_CONFIDENCE", "0.6")))   # below this, the router asks back
    answer_seconds: float = field(default_factory=lambda: float(os.getenv("SANAD_ANSWER_SECONDS", "4")))   # target for a complete answer; 0 means no limit, for computers without a graphics card
    fallback_url: str = env("SANAD_FALLBACK_URL", "")             # a second host running the same model
    assistant_database: str = env("SANAD_ASSISTANT_DATABASE", ":memory:")
    campaigns_database: str = env("SANAD_CAMPAIGNS_DATABASE", ":memory:")
    qdrant_url: str = env("SANAD_QDRANT_URL", ":memory:")
    minimum_similarity: float = field(default_factory=lambda: float(os.getenv("SANAD_MIN_SIMILARITY", "0.35")))   # vector search; calibrate per model
    minimum_relevance: float | None = field(default_factory=lambda: float(os.environ["SANAD_MIN_RELEVANCE"]) if os.getenv("SANAD_MIN_RELEVANCE") else None)   # empty uses the re-ranker's own
    kafka_servers: str = env("SANAD_KAFKA_SERVERS", "")            # empty keeps personalization in memory
    clickhouse_url: str = env("SANAD_CLICKHOUSE_URL", "http://127.0.0.1:8123/customers")
    redis_url: str = env("SANAD_REDIS_URL", "redis://127.0.0.1:6379/0")
    personalization_url: str = env("SANAD_PERSONALIZATION_URL", "http://127.0.0.1:8002")
    mlflow_url: str = env("SANAD_MLFLOW_URL", "")                 # empty keeps scores in a file
    secret: str = env("SANAD_SECRET", "demo-only-secret")
    demo_password: str = env("SANAD_DEMO_PASSWORD", "sanad-demo")
    secure_cookie: bool = field(default_factory=lambda: os.getenv("SANAD_SECURE_COOKIE", "no") == "yes")   # yes behind HTTPS
    campaigns_url: str = env("SANAD_CAMPAIGNS_URL", "http://127.0.0.1:8001")
    assistant_url: str = env("SANAD_ASSISTANT_URL", "http://127.0.0.1:8000")
    portal_page: str = env("SANAD_PORTAL_PAGE", "http://localhost:8001")
    assistant_page: str = env("SANAD_ASSISTANT_PAGE", "http://localhost:8000")
    store_key: str = env("SANAD_STORE_KEY", "demo-only-store-key")  # lets the shop read live campaigns, nothing else
    policies: Path = field(default_factory=lambda: Path(os.getenv("SANAD_POLICIES") or Path(__file__).resolve().parents[3] / "data" / "policies"))
    policy_check_seconds: float = field(default_factory=lambda: float(os.getenv("SANAD_POLICY_CHECK_SECONDS", "2")))
