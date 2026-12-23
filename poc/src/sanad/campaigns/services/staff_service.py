"""Sign-in for staff. Customers have no account here."""
from ...shared.security.passwords import password_matches_account
from ..domain.models import Staff
from ..domain.repositories import StaffRepository


class StaffService:
    def __init__(self, staff: StaffRepository):
        self.staff = staff

    def sign_in(self, username: str, password: str) -> Staff | None:
        found = self.staff.by_username(username.strip().lower())
        return found[0] if password_matches_account(password, found[1] if found else None) else None

    def find(self, staff_id: str) -> Staff | None:
        return self.staff.by_id(staff_id)
