"""Shared text handling: Arabic normalization, words, and a tiny meaning map."""
import re

STOP = set("a an and are be can could do does for from i if in is it my not of on or the them they this to was what when where will with you your me how s "
           "في من على عن هل ما ماذا هذا هذه ذلك إذا اذا لو أن ان كان كانت لا لم مع يمكن ممكن أو او التي الذي حتى أنا انا كيف متى و".split())
# Words that mean the same thing in this store. Used to spot products, and by the offline mode.
SAME = {"earphone": "headphone", "earbud": "headphone", "سماع": "سماعات", "سماعه": "سماعات",
        "open": "seal", "unseal": "seal", "فتحت": "ختم", "فتحتها": "ختم", "مفتوح": "ختم", "مفتوحه": "ختم",
        "refund": "return", "ارجع": "ارجاع", "ارجعها": "ارجاع", "ارجاعها": "ارجاع", "استرجاع": "ارجاع",
        "damag": "broken", "damage": "broken", "arriv": "arrive", "charg": "charger",
        "ارجعه": "ارجاع", "فتحه": "ختم", "اكل": "اغذيه", "شواحن": "شاحن", "charger": "charger", "smash": "broken", "تالفه": "مكسوره", "مكسور": "مكسوره", "مكسورا": "ختم"}


def is_arabic(text):
    return bool(re.search(r"[\u0600-\u06FF]", text))


def normalize(text):
    text = re.sub(r"[\u064B-\u0652\u0640]", "", text.lower())      # diacritics and stretching
    return re.sub(r"[أإآ]", "ا", text).replace("ة", "ه").replace("ى", "ي")


def stem(word):
    if is_arabic(word):
        return word[2:] if word.startswith("ال") and len(word) > 4 else word
    for end in ("ing", "ed", "s"):
        if word.endswith(end) and len(word) - len(end) >= 4:
            return word[: -len(end)]
    return word


def words(text):
    """Exact words, for BM25. A code such as SKU-4471 stays in one piece."""
    stop = {normalize(w) for w in STOP}
    return [stem(w) for w in re.findall(r"sku-\d+|\w+", normalize(text)) if w not in stop]


def meanings(text):
    """Words mapped to a shared meaning."""
    return [SAME.get(w, w) for w in words(text)]
