from ....shared.persistence.database import Database
from ...domain.models import Product
from ...domain.repositories import AudienceRepository, CatalogueRepository


class SqlCatalogueRepository(CatalogueRepository):
    def __init__(self, database: Database):
        self.database = database

    def search(self, category: str, words: str) -> list[Product]:
        wanted = [word.rstrip("s") for word in words.lower().split()]
        return [p for p in self._in(category) if not wanted or any(word in p.name.lower() for word in wanted)]

    def get(self, category: str, skus: list[str]) -> list[Product]:
        return [p for p in self._in(category) if p.sku in skus]

    def _in(self, category: str) -> list[Product]:
        rows = self.database.read("SELECT sku, name, category, stock, price, cost FROM product WHERE category = ? ORDER BY sku", category)
        return [Product(*row[:4], price=float(row[4]), cost=float(row[5])) for row in rows]


class SqlAudienceRepository(AudienceRepository):
    def __init__(self, database: Database):
        self.database = database

    def segments(self) -> list[str]:
        return [name for (name,) in self.database.read("SELECT name FROM segment ORDER BY name")]

    def count(self, segment: str) -> int:
        return self.database.read("SELECT customers FROM segment WHERE name = ?", segment)[0][0]
