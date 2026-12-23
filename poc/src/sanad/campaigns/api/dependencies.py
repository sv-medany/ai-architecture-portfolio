"""Who is signed in, and what may they do? Checked against the database on every request."""
from fastapi import Depends, HTTPException, Request

from ...shared.security.tokens import Identity, verify_token
from ...shared.web.access import check_rate
from ..domain.models import Permission, Staff

COOKIE = "sanad_staff"


def signed_in(request: Request) -> Staff:
    identity = verify_token(request.cookies.get(COOKIE, ""), request.app.state.settings.secret)
    staff = identity and request.app.state.staff.find(identity.id)
    if not staff:
        raise HTTPException(401, "Please sign in")
    return staff


def may(permission: Permission):
    def check(request: Request, staff: Staff = Depends(signed_in)) -> Staff:
        if not staff.may(permission):
            raise HTTPException(403, "Your role can't do this")
        check_rate(request, Identity(staff.role, staff.id))
        return staff
    return check
