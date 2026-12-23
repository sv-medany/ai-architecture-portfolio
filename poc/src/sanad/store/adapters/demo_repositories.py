from ...shared.demo_data import CUSTOMERS, PRODUCTS
from ..domain.models import Item
from ..domain.ports import CustomerRepository, ItemRepository


class DemoItems(ItemRepository):
    def all(self) -> list[Item]:
        return [Item(sku, name, category, picture, price, stock) for sku, name, category, stock, price, _cost, picture in PRODUCTS]


class DemoCustomers(CustomerRepository):
    def name(self, customer_id: str) -> str | None:
        return CUSTOMERS[customer_id][0] if customer_id in CUSTOMERS else None
