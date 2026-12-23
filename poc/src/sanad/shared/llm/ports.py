"""What both services need from a model, without naming a vendor."""
from abc import ABC, abstractmethod

from .models import Message, ModelTurn, ToolSpec


class ModelUnavailable(Exception):
    """A model host failed, timed out or returned something unusable."""


class ChatModel(ABC):
    name: str

    @abstractmethod
    def complete(self, system: str, user: str, schema: dict | None = None) -> str: ...

    @abstractmethod
    def next_turn(self, messages: list[Message], tools: list[ToolSpec]) -> ModelTurn: ...


class Embedder(ABC):
    name: str                                      # stored with every vector, so models are never mixed
    minimum_similarity: float                      # results below this are not candidates

    @abstractmethod
    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...

    @abstractmethod
    def embed_question(self, text: str) -> list[float]: ...


class ModelFactory(ABC):
    """Creates a matching family of models."""

    @abstractmethod
    def embedder(self) -> Embedder: ...

    @abstractmethod
    def chat_hosts(self) -> list[ChatModel]: ...
