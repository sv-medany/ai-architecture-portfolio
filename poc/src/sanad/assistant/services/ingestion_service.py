"""Offline path: policies in, tested index out. Customers keep using the old index until the switch."""
import hashlib
import json
import time

from ...shared.llm.ports import Embedder
from ..domain.chunking import RejectedPolicy, close_older_versions, parse_policy
from ..domain.models import Chunk, IndexCheck, IngestionRun, IngestionStep, RunStatus
from ..domain.ports import PolicyStore, VectorIndex
from ..domain.repositories import IngestionRunRepository
from .retrieval_service import RetrievalService


class StepLog:
    """Writes down each step of one run, so the policy team sees where a document was stopped."""

    def __init__(self) -> None:
        self.steps: list[IngestionStep] = []
        self.name, self.started = "", 0.0

    def start(self, name: str) -> None:
        self.name, self.started = name, time.perf_counter()

    def done(self, detail: str, ok: bool = True) -> None:
        self.steps.append(IngestionStep(self.name, ok, round(time.perf_counter() - self.started, 3), detail))


class IngestionService:
    def __init__(self, store: PolicyStore, embedder: Embedder, index: VectorIndex, retrieval: RetrievalService, runs: IngestionRunRepository,
                 checks: list[IndexCheck], batch_size: int = 4):
        self.store, self.embedder, self.index, self.retrieval, self.runs = store, embedder, index, retrieval, runs
        self.checks, self.batch_size = checks, batch_size

    def run_if_changed(self, today: str) -> IngestionRun | None:
        """Returns None when the documents are the same as last time."""
        documents = self.store.documents()
        fingerprint = hashlib.sha256(json.dumps([self.embedder.name, documents], sort_keys=True).encode()).hexdigest()
        last = self.runs.latest()
        if last and last[0].fingerprint == fingerprint:
            return None
        started, clauses, embedded, log = time.perf_counter(), 0, 0, StepLog()
        try:
            log.start("Read and check")
            parsed = [parse_policy(raw) for raw in documents.values()]
            log.done(f"{len(documents)} documents, no hidden instructions")
            log.start("Split into clauses")
            chunks = close_older_versions([chunk for policy in parsed for chunk in policy])
            clauses = len(chunks)
            log.done(f"{clauses} clauses with language and dates")
            embedded = self._publish(chunks, today, log)
            status, note = RunStatus.LIVE, "new index is live"
        except RejectedPolicy as reason:
            log.done(str(reason), ok=False)
            status, note = RunStatus.REJECTED, f"{reason}. The old index stays live"
        run = IngestionRun(fingerprint, status, clauses, embedded, round(time.perf_counter() - started, 2), note, log.steps)
        self.runs.add(run)
        return run

    def _publish(self, chunks: list[Chunk], today: str, log: StepLog) -> int:
        log.start("Embed")
        if not chunks:
            raise RejectedPolicy("there are no documents")
        vectors = self.index.known_vectors(self.embedder.name)
        new = list(dict.fromkeys(c.text for c in chunks if c.text not in vectors))
        for start in range(0, len(new), self.batch_size):                 # small batches, so chat never waits long
            batch = new[start:start + self.batch_size]
            vectors.update(zip(batch, self.embedder.embed_documents(batch), strict=True))
        log.done(f"{len(new)} new, the rest reused")
        log.start("Build a new index")
        name = self.index.build(chunks, [vectors[c.text] for c in chunks], self.embedder.name)
        log.done("beside the live one")
        log.start("Ask the test questions")
        try:
            self._quality_gate(name, today)
        except RejectedPolicy:
            self.index.discard(name)
            raise
        log.done(f"{len(self.checks)} of {len(self.checks)} found the right clause")
        log.start("Switch")
        self.index.go_live(name)
        log.done("customers get the new index")
        return len(new)

    def _quality_gate(self, name: str, today: str) -> None:
        for check in self.checks:
            found = self.retrieval.run(check.question, check.language, today, name)
            if not any(check.must_find in chunk.text for chunk in found):
                raise RejectedPolicy(f"test question failed: '{check.question}'")
