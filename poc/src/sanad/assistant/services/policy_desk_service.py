"""The policy team's side: publish a document, or take one away. The Ingestion Worker does the rest."""
from dataclasses import dataclass

from ...shared.security.passwords import password_matches_account
from ..domain.chunking import RejectedPolicy, read_header
from ..domain.models import PolicyChange, PolicyEditor
from ..domain.ports import PolicyStore
from ..domain.repositories import PolicyChangeRepository, PolicyEditorRepository


class NotAccepted(ValueError):
    """The document can't be published. The message says why."""


@dataclass(frozen=True)
class Desk:
    documents: list[str]
    changes: list[PolicyChange]


class PolicyDeskService:
    def __init__(self, store: PolicyStore, editors: PolicyEditorRepository, changes: PolicyChangeRepository):
        self.store, self.editors, self.changes = store, editors, changes

    def sign_in(self, username: str, password: str) -> PolicyEditor | None:
        found = self.editors.by_username(username.strip().lower())
        return found[0] if password_matches_account(password, found[1] if found else None) else None

    def find(self, editor_id: str) -> PolicyEditor | None:
        return self.editors.by_id(editor_id)

    def now(self) -> Desk:
        return Desk([name.removesuffix(".md") for name in self.store.documents()], self.changes.latest(10))

    def publish(self, text: str, editor: PolicyEditor) -> str:
        """Published versions never change, so an old order can always be explained."""
        text = text.replace("\r\n", "\n")
        try:
            document, _, _ = read_header(text)
        except RejectedPolicy as reason:
            raise NotAccepted(str(reason)) from reason
        if not document.replace("-", "").isalnum():
            raise NotAccepted("the doc_id may only have letters, digits and dashes")
        if f"{document}.md" in self.store.documents():
            raise NotAccepted(f"{document} is already published. Use a higher version number")
        self.store.save(f"{document}.md", text)
        self.changes.add(document, "published", editor.id)
        return document

    def withdraw(self, document: str, editor: PolicyEditor) -> None:
        if f"{document}.md" not in self.store.documents():
            raise NotAccepted(f"{document} is not published")
        self.store.remove(f"{document}.md")
        self.changes.add(document, "withdrawn", editor.id)
