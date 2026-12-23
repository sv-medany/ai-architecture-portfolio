"""Run `python -m sanad.check_models` before the first start. It checks every local model and warms it up."""
import sys
import time
from collections.abc import Callable

from .shared.config import Settings
from .shared.llm.ollama import OllamaChat, OllamaClient, OllamaEmbedder
from .shared.llm.ports import ModelUnavailable


def main() -> int:
    settings = Settings()
    if settings.mode == "offline":
        print("Offline mode: no models needed")
        return 0
    client = OllamaClient(settings.ollama_url, settings.model_timeout)
    try:
        installed = client.models()
    except ModelUnavailable:
        print(f"Ollama is not answering at {settings.ollama_url}. Start it, or set SANAD_MODE=offline.")
        return 1
    if missing := [m for m in (settings.chat_model, settings.embedding_model, settings.judge_model) if m and m not in installed]:
        print("\n".join(f"Missing model. Run: ollama pull {model}" for model in missing))
        return 1
    try:
        warm_up(settings.embedding_model, lambda: OllamaEmbedder(client, settings.embedding_model).embed_question("hello"))
        warm_up(settings.chat_model, lambda: OllamaChat(client, settings.chat_model).complete("Answer in one word.", "Say hello"))
        warm_up(settings.reranker_model, lambda: load_reranker(settings.reranker_model))
    except Exception as error:
        print(f"A model did not answer: {error}")
        return 1
    print("Every model is ready")
    return 0


def warm_up(name: str, use: Callable[[], object]) -> None:
    started = time.perf_counter()
    use()
    print(f"{name} answered in {time.perf_counter() - started:.1f} s", flush=True)


def load_reranker(name: str) -> None:
    from fastembed.rerank.cross_encoder import TextCrossEncoder
    list(TextCrossEncoder(name).rerank("return time", ["Headphones can be returned within 7 days."]))      # the first time, this downloads it


if __name__ == "__main__":
    sys.exit(main())
