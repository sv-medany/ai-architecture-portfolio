import pytest

from sanad.campaigns.domain.models import Brief, Draft, Product, VersionStatus
from sanad.campaigns.domain.rules import NotAllowed, approve_as_lead, approve_as_manager, choose_products, problems

HEADPHONES = Product("AUD-101", "Headphones", "electronics", 240, 299, 180)


def draft(discount=10, audience=100, **extra):
    return Draft(1, ["AUD-101"], discount, "loyal", audience, "ar", "en", **extra)


def test_the_managers_choices_beat_the_models():
    assert choose_products([HEADPHONES], Brief(must_include=["SKU-4471"], must_leave_out=["AUD-101"])) == ["SKU-4471"]


def test_low_margin_and_low_stock_are_caught():
    assert problems([HEADPHONES], Brief(), 10) == []
    assert "margin" in problems([HEADPHONES], Brief(), 40)[0]
    assert "stock" in problems([Product("X", "X", "electronics", 1, 100, 10)], Brief(), 0)[0]


def approved(**changes):
    d = draft(**changes)
    approve_as_manager(d, 1, "m1")
    return d


def test_big_campaigns_need_two_people():
    assert approved().status == VersionStatus.LIVE
    for big in (approved(discount=30), approved(audience=20_000)):
        assert big.status == VersionStatus.WAITING_FOR_LEAD
        approve_as_lead(big, 1, "l1")
        assert big.status == VersionStatus.LIVE and [a.staff_id for a in big.approvals] == ["m1", "l1"]


def test_only_the_reviewed_version_can_be_approved():
    with pytest.raises(NotAllowed, match="changed"):
        approve_as_manager(draft(), 2, "m1")


def test_nothing_is_approved_twice():
    with pytest.raises(NotAllowed, match="already live"):
        approve_as_manager(approved(), 1, "m1")


def test_the_lead_cannot_go_first():
    with pytest.raises(NotAllowed, match="manager has to approve first"):
        approve_as_lead(draft(), 1, "l1")
