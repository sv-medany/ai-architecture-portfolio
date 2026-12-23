from fastapi import HTTPException, Response

from ....shared.config import Settings
from ....shared.security.tokens import LIFETIME, Identity, make_token
from ....shared.web.rate_limit import RateLimiter
from ...services.staff_service import StaffService
from ..dependencies import COOKIE
from ..schemas import LoginForm, StaffView


class StaffController:
    def __init__(self, staff: StaffService, settings: Settings):
        self.staff, self.settings, self.attempts = staff, settings, RateLimiter(limit=5)

    def sign_in(self, form: LoginForm, response: Response) -> StaffView:
        if not self.attempts.allow(form.username.strip().lower()):
            raise HTTPException(429, "Too many attempts. Please wait a minute")
        person = self.staff.sign_in(form.username, form.password)
        if person is None:
            raise HTTPException(401, "Wrong name or password")
        token = make_token(Identity(person.role, person.id), self.settings.secret)
        response.set_cookie(COOKIE, token, max_age=LIFETIME, httponly=True, samesite="strict", secure=self.settings.secure_cookie)
        return StaffView.model_validate(person)

    @staticmethod
    def sign_out(response: Response) -> None:
        response.delete_cookie(COOKIE)
