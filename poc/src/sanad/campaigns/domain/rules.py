"""Campaign rules, in code. The model can't talk its way past these."""
from .models import Approval, Brief, Draft, Product, VersionStatus

MINIMUM_MARGIN = 0.15
MINIMUM_STOCK = 20
BIG_DISCOUNT = 25
BIG_AUDIENCE = 10_000


class NotAllowed(Exception):
    """The step breaks a rule. The message is safe to show."""


def choose_products(found: list[Product], brief: Brief) -> list[str]:
    """The manager's choices always win over the model's."""
    chosen = {p.sku for p in found} | set(brief.must_include)
    return sorted(chosen - set(brief.must_leave_out))


def problems(products: list[Product], brief: Brief, discount: int) -> list[str]:
    found = [f"{p.sku} has only {p.stock} in stock" for p in products if p.stock < MINIMUM_STOCK]
    found += [f"{p.sku} keeps only {p.margin_after(discount):.0%} margin" for p in products if p.margin_after(discount) < MINIMUM_MARGIN]
    clash = set(brief.must_include) & set(brief.must_leave_out)
    return found + [f"{sku} is both included and left out" for sku in sorted(clash)] + (["no products"] if not products else [])


def is_high_risk(draft: Draft) -> bool:
    return draft.discount >= BIG_DISCOUNT or draft.audience >= BIG_AUDIENCE


def approve_as_manager(draft: Draft | None, version: int, staff_id: str) -> None:
    _same_version(draft, version, VersionStatus.DRAFT)
    draft.approvals.append(Approval("manager", staff_id))
    draft.status = VersionStatus.WAITING_FOR_LEAD if is_high_risk(draft) else VersionStatus.LIVE


def approve_as_lead(draft: Draft | None, version: int, staff_id: str) -> None:
    _same_version(draft, version, VersionStatus.WAITING_FOR_LEAD)
    draft.approvals.append(Approval("lead", staff_id))
    draft.status = VersionStatus.LIVE


def _same_version(draft: Draft | None, version: int, expected: VersionStatus) -> None:
    if draft is None or draft.version != version:
        raise NotAllowed("The draft has changed. Please review the latest version")
    if draft.status == VersionStatus.DRAFT != expected:
        raise NotAllowed("The category manager has to approve first")
    if draft.status != expected:
        raise NotAllowed(f"This version is already {draft.status.replace('_', ' ')}")
