"""What goes into a model and what comes out."""
from dataclasses import dataclass, field
from enum import StrEnum


class Role(StrEnum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


@dataclass(frozen=True)
class ToolCall:
    """A tool the model wants to run. The arguments are untrusted until the tool checks them."""
    name: str
    arguments: dict


@dataclass(frozen=True)
class Message:
    role: Role
    content: str
    tool_calls: tuple[ToolCall, ...] = ()
    tool_name: str = ""


@dataclass(frozen=True)
class ToolSpec:
    """How a tool is described to the model."""
    name: str
    description: str
    parameters: dict                 # JSON Schema


@dataclass(frozen=True)
class ModelTurn:
    """Either some text for the user, or tools the model wants to run."""
    text: str = ""
    calls: list[ToolCall] = field(default_factory=list)


@dataclass(frozen=True)
class Completion:
    text: str
    host: str
