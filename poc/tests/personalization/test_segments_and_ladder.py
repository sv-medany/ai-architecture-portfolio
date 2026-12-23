import pytest

from sanad.personalization.domain.ladder import rung_for
from sanad.personalization.domain.models import CustomerFacts, LiveActivity, Profile, Rung, Segment
from sanad.personalization.domain.segmentation import segment_of


@pytest.mark.parametrize("orders,days,segment", [
    (0, None, Segment.NEW), (1, 10, Segment.REGULAR), (2, 45, Segment.REGULAR), (3, 45, Segment.LOYAL), (3, 46, Segment.REGULAR), (9, 90, Segment.REGULAR), (9, 91, Segment.AT_RISK), (1, 91, Segment.AT_RISK)])
def test_segment_boundaries(orders, days, segment):
    assert segment_of(CustomerFacts("c", 20, orders, 100, days, 100, {})) == segment


def profile(events, orders):
    return Profile("c", Segment.NEW, events, orders, 0, None, None)


@pytest.mark.parametrize("known,live,rung", [
    (None, 0, Rung.POPULAR), (None, 2, Rung.POPULAR), (None, 3, Rung.SEGMENT), (profile(2, 0), 1, Rung.SEGMENT),
    (profile(50, 0), 0, Rung.SEGMENT), (profile(9, 1), 0, Rung.SEGMENT), (profile(9, 1), 1, Rung.PERSONAL)])
def test_customers_climb_as_we_learn_more(known, live, rung):
    assert rung_for(known, LiveActivity(live)) == rung
