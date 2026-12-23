"""Rules for the Intent Router and the Query Rewriter."""
import re

from ...shared.dates import hide_dates, mentions_date
from ...shared.text import meanings
from .models import PinnedFacts

PRODUCTS = {"headphone": "headphones", "سماعات": "السماعات", "charger": "charger", "شاحن": "الشاحن", "food": "food", "اغذيه": "الأغذية"}
GREETING = re.compile(r"^\W*(hi|hello|hey|thanks|thank you|good (morning|evening)|السلام عليكم|مرحبا|اهلا|أهلا|شكرا)\W*$", re.I)
ORDER = re.compile(r"\border\b|طلبي|الطلب|طلب", re.I)
STATUS = re.compile(r"where|status|arriv(e|ing)\b|track|when will|وين|فين|متى|حالة", re.I)
POLICY = re.compile(r"return|refund|exchange|policy|open|seal|broken|damage|days|رجع|رجاع|استرداد|سياسة|فتح|مكسور|تالف", re.I)
TOPIC = re.compile(r"\b(deliver\w*|shipping|shipment|courier|parcel|warrant\w*|guarantee|packag\w*|receipt|fault\w*|water damage)\b|توصيل|شحن|شحنة|مندوب|ضمان|كفالة|فاتورة|عيب", re.I)
POINTS_BACK = re.compile(r"\bit\b|\bthem\b|ه\W*$", re.I)
BOUGHT = re.compile(r"\b(bought|purchased|purchase date|date of purchase|i ordered)\b|اشتريت|شريت|تاريخ الشراء", re.I)
ORDER_NUMBER = re.compile(r"(?<![\w-])\d{4}(?!\w)")


def find_order_number(text: str) -> str | None:
    found = ORDER_NUMBER.search(hide_dates(text))                  # the year in a date is not an order number
    return str(int(found.group())).zfill(4) if found else None     # also turns ١٠٤٢ into 1042


def find_product(text: str) -> str | None:
    named = [PRODUCTS[w] for w in meanings(text) if w in PRODUCTS]
    return named[-1] if named else None


def claims_purchase(text: str) -> bool:
    """The customer talks about a past purchase, so only the order record can say which policy applies."""
    return bool(BOUGHT.search(text)) or (mentions_date(text) and bool(POLICY.search(text)))


def is_greeting(text: str) -> bool:
    return bool(GREETING.match(text))


def route(text: str, pinned: PinnedFacts) -> set[str]:
    """Returns small_talk, order, policy, or order and policy. Empty means the rules can't tell."""
    if is_greeting(text):
        return {"small_talk"}
    roads: set[str] = set()
    if ORDER.search(text) or text.strip().isdigit() or (STATUS.search(text) and pinned.order_id):
        roads.add("order")
    if claims_purchase(text):
        roads |= {"order", "policy"}
    if POLICY.search(text) or TOPIC.search(text) or find_product(text):
        roads.add("policy")
    if roads == {"policy"} and pinned.order_id and not find_product(text) and POINTS_BACK.search(text):
        roads.add("order")                 # "can I return it?" means the order we just discussed
    return roads


def rewrite(text: str, pinned: PinnedFacts) -> str:
    """Make a follow-up searchable by adding the product it refers to."""
    clean = re.sub(r"\[[A-Z_]+\]", " ", ORDER.sub(" ", ORDER_NUMBER.sub(" ", hide_dates(text))))
    clean = re.sub(r"\s+([?؟!.,])", r"\1", " ".join(clean.split()))
    return clean if find_product(clean) or not pinned.product else f"{clean} ({pinned.product})"
