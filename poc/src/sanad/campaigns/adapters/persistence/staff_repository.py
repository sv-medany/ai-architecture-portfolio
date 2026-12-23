from ....shared.persistence.database import Database
from ...domain.models import Staff
from ...domain.repositories import StaffRepository


class SqlStaffRepository(StaffRepository):
    def __init__(self, database: Database):
        self.database = database

    def by_id(self, staff_id: str) -> Staff | None:
        found = self._find("id", staff_id)
        return found[0] if found else None

    def by_username(self, username: str) -> tuple[Staff, str] | None:
        return self._find("username", username)

    def _find(self, column: str, value: str) -> tuple[Staff, str] | None:
        rows = self.database.read(
            f"""SELECT s.id, s.username, s.full_name, s.role, s.category, s.password_hash, p.permission
                FROM staff s JOIN role_permission p ON p.role = s.role
                WHERE s.{column} = ? AND s.is_active""", value)
        if not rows:
            return None
        return Staff(*rows[0][:5], permissions=frozenset(row[6] for row in rows)), rows[0][5]
