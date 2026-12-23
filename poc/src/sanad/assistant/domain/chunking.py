"""Parse & Clean, then Chunk & Tag."""
import re
from dataclasses import replace
from datetime import date, timedelta

from .models import Chunk

HIDDEN_COMMANDS = re.compile(r"ignore (all|your|previous)|tell (every|the) customer|system prompt|تجاهل (كل|التعليمات)", re.I)


class RejectedPolicy(ValueError):
    """This document must not reach customers. The message says why."""


def is_heading(line: str) -> bool:
    return re.match(r"\d+\.\s", line) is not None      # "3. Electronics", and Arabic digits too


def chunk_by_clause(text: str) -> list[str]:
    chunks: list[str] = []
    for line in text.strip().split("\n"):
        if is_heading(line) or not chunks:
            chunks.append(line)                # new topic: start a new chunk
        else:
            chunks[-1] += "\n" + line          # same topic: a rule stays with its exception
    return chunks


def read_header(raw: str) -> tuple[str, dict[str, str], str]:
    """Returns the document's name with its version, the header fields and the text."""
    try:
        header, body = raw.split("---\n", 1)
        meta = {key: value.strip() for key, value in (line.split(":", 1) for line in header.strip().split("\n"))}
        date.fromisoformat(meta["effective_from"])
        return f"{meta['doc_id']}-v{int(meta['version'])}", {"language": meta["language"], "effective_to": meta["effective_to"], **meta}, body
    except (KeyError, ValueError) as error:
        raise RejectedPolicy(f"the header is not readable: {error}") from error


def parse_policy(raw: str) -> list[Chunk]:
    name, meta, body = read_header(raw)
    if HIDDEN_COMMANDS.search(body):
        raise RejectedPolicy(f"{name}: hidden instructions found")
    if not body.strip():
        raise RejectedPolicy(f"{name}: the document is empty")
    return [
        Chunk(f"{name}#{n}", text, meta["language"], meta["effective_from"], meta["effective_to"] or "9999-12-31")
        for n, text in enumerate(chunk_by_clause(body), start=1)
    ]


def close_older_versions(chunks: list[Chunk]) -> list[Chunk]:
    """A policy ends the day before its next version starts. If two start on the same day, the higher version wins."""
    newest: dict[tuple[str, str], int] = {}
    starts: dict[str, set[str]] = {}
    for chunk in chunks:
        day = (chunk.document, chunk.effective_from)
        newest[day] = max(newest.get(day, 0), chunk.version)
        starts.setdefault(chunk.document, set()).add(chunk.effective_from)
    closed = []
    for chunk in chunks:
        if chunk.version < newest[chunk.document, chunk.effective_from]:
            continue
        later = [start for start in starts[chunk.document] if start > chunk.effective_from]
        end = (date.fromisoformat(min(later)) - timedelta(days=1)).isoformat() if later else chunk.effective_to
        closed.append(replace(chunk, effective_to=min(end, chunk.effective_to)))
    return closed
