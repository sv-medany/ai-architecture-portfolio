from uuid import NAMESPACE_URL, uuid5

from qdrant_client import QdrantClient, models

from ..domain.ports import Vectors, VectorStore

CUSTOMERS, PRODUCTS = "customer-tower", "product-tower"


class QdrantVectors(VectorStore):
    def __init__(self, url: str):
        self.db = QdrantClient(url, timeout=5)

    def go_live(self, run: str, customers: Vectors, products: Vectors) -> None:
        old = {a.alias_name: a.collection_name for a in self.db.get_aliases().aliases if a.alias_name in (CUSTOMERS, PRODUCTS)}
        switch: list = [models.DeleteAliasOperation(delete_alias=models.DeleteAlias(alias_name=name)) for name in old]
        for alias, vectors in ((CUSTOMERS, customers), (PRODUCTS, products)):
            name = f"{alias}-{run}"
            self.db.create_collection(name, vectors_config=models.VectorParams(size=len(next(iter(vectors.values()))), distance=models.Distance.DOT))
            points = [models.PointStruct(id=_id(key), vector=vector, payload={"key": key}) for key, vector in vectors.items()]
            for start in range(0, len(points), 500):
                self.db.upsert(name, points[start:start + 500])
            switch.append(models.CreateAliasOperation(create_alias=models.CreateAlias(collection_name=name, alias_name=alias)))
        self.db.update_collection_aliases(switch)                          # both towers in one step
        for collection in old.values():
            self.db.delete_collection(collection)

    def nearest_products(self, customer_id: str, limit: int) -> list[str]:
        if not self.db.collection_exists(CUSTOMERS):
            return []
        mine = self.db.retrieve(CUSTOMERS, [_id(customer_id)], with_vectors=True)
        return [p.payload["key"] for p in self.db.query_points(PRODUCTS, query=mine[0].vector, limit=limit).points] if mine else []


def _id(key: str) -> str:
    return str(uuid5(NAMESPACE_URL, key))
