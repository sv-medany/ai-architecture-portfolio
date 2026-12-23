"""Knowledge Index in Qdrant. Runs inside this process unless it gets a server URL."""
from collections.abc import Iterator
from contextlib import contextmanager
from uuid import uuid4

from qdrant_client import QdrantClient, models
from qdrant_client.http.exceptions import ResponseHandlingException, UnexpectedResponse

from ...domain.models import Chunk
from ...domain.ports import IndexUnavailable, VectorIndex

LIVE = "policies"                    # an alias, so a new index goes live in one step
PAGE = 256
FILTERS = (("language", models.PayloadSchemaType.KEYWORD), ("from_day", models.PayloadSchemaType.INTEGER), ("to_day", models.PayloadSchemaType.INTEGER))


def as_number(date: str) -> int:
    return int(date.replace("-", ""))


@contextmanager
def errors_translated() -> Iterator[None]:
    try:
        yield
    except (ResponseHandlingException, UnexpectedResponse) as error:
        raise IndexUnavailable(str(error)) from error


class QdrantIndex(VectorIndex):
    def __init__(self, url: str = ":memory:"):
        self.is_server = url != ":memory:"
        self.db = QdrantClient(url, timeout=10) if self.is_server else QdrantClient(url)

    def build(self, chunks: list[Chunk], vectors: list[list[float]], model: str) -> str:
        """Creates a new index next to the live one. Customers don't see it yet."""
        name = f"{LIVE}-{uuid4().hex[:8]}"
        points = [
            models.PointStruct(id=n, vector=vector, payload={
                "id": c.id, "text": c.text, "language": c.language, "effective_from": c.effective_from, "effective_to": c.effective_to,
                "from_day": as_number(c.effective_from), "to_day": as_number(c.effective_to), "embedding_model": model})
            for n, (c, vector) in enumerate(zip(chunks, vectors, strict=True))]
        with errors_translated():
            self.db.create_collection(name, vectors_config=models.VectorParams(size=len(vectors[0]), distance=models.Distance.COSINE))
            for field, kind in FILTERS if self.is_server else ():
                self.db.create_payload_index(name, field, kind)
            for start in range(0, len(points), PAGE):
                self.db.upsert(name, points[start:start + PAGE])
        return name

    def go_live(self, name: str) -> None:
        with errors_translated():
            old = [a.collection_name for a in self.db.get_aliases().aliases if a.alias_name == LIVE]
            switch: list = [models.DeleteAliasOperation(delete_alias=models.DeleteAlias(alias_name=LIVE))] if old else []
            switch.append(models.CreateAliasOperation(create_alias=models.CreateAlias(collection_name=name, alias_name=LIVE)))
            self.db.update_collection_aliases(switch)
            for collection in old:
                self.db.delete_collection(collection)

    def discard(self, name: str) -> None:
        with errors_translated():
            self.db.delete_collection(name)

    def known_vectors(self, model: str) -> dict[str, list[float]]:
        """Vectors already made by this model, so unchanged clauses are not embedded again."""
        with errors_translated():
            if not any(a.alias_name == LIVE for a in self.db.get_aliases().aliases):
                return {}
            same_model = models.Filter(must=[models.FieldCondition(key="embedding_model", match=models.MatchValue(value=model))])
            return {p.payload["text"]: p.vector for p in self._scroll(LIVE, same_model, with_vectors=True)}

    def nearest(self, vector: list[float], language: str, date: str, model: str, limit: int, name: str | None = None, minimum: float = 0.0) -> list[Chunk]:
        rule = self._rule(language, date)
        rule.must.append(models.FieldCondition(key="embedding_model", match=models.MatchValue(value=model)))
        with errors_translated():
            return [self._chunk(p) for p in self.db.query_points(name or LIVE, query=vector, query_filter=rule, limit=limit, score_threshold=minimum).points]

    def in_force(self, language: str, date: str, name: str | None = None) -> list[Chunk]:
        with errors_translated():
            return [self._chunk(p) for p in self._scroll(name or LIVE, self._rule(language, date))]

    def _scroll(self, name: str, rule: models.Filter, with_vectors: bool = False) -> Iterator:
        page = None
        while True:
            points, page = self.db.scroll(name, scroll_filter=rule, limit=PAGE, offset=page, with_vectors=with_vectors)
            yield from points
            if page is None:
                return

    @staticmethod
    def _rule(language: str, date: str) -> models.Filter:
        day = as_number(date)
        return models.Filter(must=[
            models.FieldCondition(key="language", match=models.MatchValue(value=language)),
            models.FieldCondition(key="from_day", range=models.Range(lte=day)),
            models.FieldCondition(key="to_day", range=models.Range(gte=day))])

    @staticmethod
    def _chunk(point) -> Chunk:
        return Chunk(*(point.payload[k] for k in ("id", "text", "language", "effective_from", "effective_to")))
