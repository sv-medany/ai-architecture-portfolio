from fastapi import HTTPException, Response

from ....shared.config import Settings
from ....shared.security.tokens import LIFETIME, POLICY_EDITOR, Identity, make_token
from ....shared.web.rate_limit import RateLimiter
from ...domain.models import PolicyEditor
from ...services.policy_desk_service import NotAccepted, PolicyDeskService
from ..dependencies import COOKIE
from ..schemas import DeskView, EditorView, LoginForm, PolicyUpload, PublishedView


class DeskController:
    def __init__(self, desk: PolicyDeskService, settings: Settings):
        self.desk, self.settings, self.attempts = desk, settings, RateLimiter(limit=5)

    def find(self, editor_id: str) -> PolicyEditor | None:
        return self.desk.find(editor_id)

    def sign_in(self, form: LoginForm, response: Response) -> EditorView:
        if not self.attempts.allow(form.username.strip().lower()):
            raise HTTPException(429, "Too many attempts. Please wait a minute")
        editor = self.desk.sign_in(form.username, form.password)
        if editor is None:
            raise HTTPException(401, "Wrong name or password")
        response.set_cookie(COOKIE, make_token(Identity(POLICY_EDITOR, editor.id), self.settings.secret), max_age=LIFETIME, httponly=True, samesite="strict", secure=self.settings.secure_cookie, path="/desk")
        return EditorView.model_validate(editor)

    @staticmethod
    def sign_out(response: Response) -> None:
        response.delete_cookie(COOKIE, path="/desk")

    def now(self) -> DeskView:
        return DeskView.model_validate(self.desk.now())

    def publish(self, form: PolicyUpload, editor: PolicyEditor) -> PublishedView:
        try:
            return PublishedView(document=self.desk.publish(form.text, editor))
        except NotAccepted as reason:
            raise HTTPException(422, str(reason)) from reason

    def withdraw(self, document: str, editor: PolicyEditor) -> None:
        try:
            self.desk.withdraw(document, editor)
        except NotAccepted as reason:
            raise HTTPException(404, str(reason)) from reason
