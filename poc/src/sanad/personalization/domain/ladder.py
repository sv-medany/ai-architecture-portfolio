"""Popular, then segment, then personal. A customer climbs as we learn more."""
from .models import LiveActivity, Profile, Rung

SEGMENT_AFTER = 3                    # views, carts and orders
PERSONAL_AFTER = 10
WHY = {
    Rung.POPULAR: "We know almost nothing yet, so show what sells best",
    Rung.SEGMENT: "We know a little, so show what similar customers like",
    Rung.PERSONAL: "We know enough, so show what fits this customer",
}


def rung_for(profile: Profile | None, live: LiveActivity) -> Rung:
    events = (profile.events if profile else 0) + live.events
    if profile and profile.orders and events >= PERSONAL_AFTER:
        return Rung.PERSONAL
    return Rung.SEGMENT if events >= SEGMENT_AFTER else Rung.POPULAR
