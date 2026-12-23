"""Only the policy team reaches the policy desk. Checked against the database on every request."""
from fastapi import HTTPException, Request

from ...shared.security.tokens import POLICY_EDITOR, verify_token
from ..domain.models import PolicyEditor

COOKIE = "sanad_editor"


def signed_in_editor(request: Request) -> PolicyEditor:
    identity = verify_token(request.cookies.get(COOKIE, ""), request.app.state.settings.secret)
    editor = request.app.state.desk.find(identity.id) if identity and identity.role == POLICY_EDITOR else None
    if editor is None:
        raise HTTPException(401, "Please sign in")
    return editor
