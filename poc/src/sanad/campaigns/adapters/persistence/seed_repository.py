"""Fills an empty database with the demo shop, staff and segments."""
from ....shared.demo_data import CATEGORIES, PRODUCTS, SEGMENTS, STAFF
from ....shared.persistence.database import Database
from ....shared.security.passwords import hash_password


def seed(database: Database, password: str) -> None:
    with database.transaction() as now:
        if now.read("SELECT 1 FROM staff LIMIT 1"):
            return
        for name in CATEGORIES:
            now.write("INSERT INTO category (name) VALUES (?)", name)
        for name, customers in SEGMENTS.items():
            now.write("INSERT INTO segment (name, customers) VALUES (?, ?)", name, customers)
        for sku, name, category, stock, price, cost, _picture in PRODUCTS:
            now.write("INSERT INTO product (sku, name, category, stock, price, cost) VALUES (?, ?, ?, ?, ?, ?)", sku, name, category, stock, price, cost)
        for staff_id, username, full_name, role, category, is_active in STAFF:
            now.write("INSERT INTO staff (id, username, full_name, password_hash, role, category, is_active) VALUES (?, ?, ?, ?, ?, ?, ?)",
                      staff_id, username, full_name, hash_password(password), role, category, is_active)
