from ....shared.demo_data import POLICY_EDITORS
from ....shared.persistence.database import Database
from ....shared.security.passwords import hash_password
from ...domain.models import PolicyChange, PolicyEditor
from ...domain.repositories import PolicyChangeRepository, PolicyEditorRepository


class SqlPolicyEditorRepository(PolicyEditorRepository):
    def __init__(self, database: Database):
        self.database = database

    def by_id(self, editor_id: str) -> PolicyEditor | None:
        found = self._find("id", editor_id)
        return found[0] if found else None

    def by_username(self, username: str) -> tuple[PolicyEditor, str] | None:
        return self._find("username", username)

    def _find(self, column: str, value: str) -> tuple[PolicyEditor, str] | None:
        rows = self.database.read(f"SELECT id, username, full_name, password_hash FROM policy_editor WHERE {column} = ? AND is_active", value)
        return (PolicyEditor(*rows[0][:3]), rows[0][3]) if rows else None


class SqlPolicyChangeRepository(PolicyChangeRepository):
    def __init__(self, database: Database):
        self.database = database

    def add(self, document: str, action: str, editor_id: str) -> None:
        self.database.write("INSERT INTO policy_change (document, action, editor_id) VALUES (?, ?, ?)", document, action, editor_id)

    def latest(self, limit: int) -> list[PolicyChange]:
        rows = self.database.read("""SELECT c.document, c.action, e.full_name, CAST(c.at AS TEXT)
                                     FROM policy_change c JOIN policy_editor e ON e.id = c.editor_id ORDER BY c.id DESC LIMIT ?""", limit)
        return [PolicyChange(*row) for row in rows]


def seed_editors(database: Database, password: str) -> None:
    """Demo accounts, added once."""
    for editor_id, username, full_name in POLICY_EDITORS:
        if not database.read("SELECT 1 FROM policy_editor WHERE id = ?", editor_id):
            database.write("INSERT INTO policy_editor (id, username, full_name, password_hash) VALUES (?, ?, ?, ?) ON CONFLICT DO NOTHING", editor_id, username, full_name, hash_password(password))
