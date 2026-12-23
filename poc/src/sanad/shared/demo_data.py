"""Made-up shop data for the demo. Commerce Core and the Customer Store would provide it."""
SEGMENTS = {"loyal": 4200, "regular": 5800, "new": 2600, "at risk": 1900, "all": 14500}                # people who agreed to messages
CATEGORIES = ("electronics", "grocery", "home", "sports")
PRODUCTS = [                                                                            # sku, name, category, stock, price, cost, picture
    ("AUD-101", "Wireless headphones", "electronics", 240, 299, 180, "🎧"),
    ("AUD-102", "Studio headphones", "electronics", 60, 899, 610, "🎙️"),
    ("AUD-103", "Sport earbuds", "electronics", 12, 199, 110, "🏃"),
    ("SKU-4471", "Fast charger", "electronics", 500, 89, 40, "🔌"),
    ("COF-201", "Arabic coffee, 1 kg", "grocery", 320, 75, 48, "☕"),
    ("DAT-202", "Ajwa dates, 1 kg", "grocery", 180, 95, 60, "🌴"),
    ("HON-203", "Sidr honey", "grocery", 90, 160, 105, "🍯"),
    ("TEA-204", "Green tea", "grocery", 210, 35, 20, "🍵"),
    ("SAF-205", "Saffron, 5 g", "grocery", 70, 120, 78, "🌸"),
    ("LMP-301", "Desk lamp", "home", 110, 129, 80, "💡"),
    ("PAN-302", "Cooking pot", "home", 75, 189, 120, "🍲"),
    ("RUG-303", "Prayer rug", "home", 140, 99, 55, "🕌"),
    ("CLK-304", "Wall clock", "home", 65, 79, 45, "🕰️"),
    ("PIL-305", "Pillow set", "home", 130, 149, 90, "🛏️"),
    ("BAL-401", "Football", "sports", 160, 85, 50, "⚽"),
    ("SHO-402", "Running shoes", "sports", 95, 349, 220, "👟"),
    ("MAT-403", "Yoga mat", "sports", 120, 110, 65, "🧘"),
    ("BOT-404", "Water bottle", "sports", 300, 45, 22, "🥤"),
    ("BIK-405", "City bike", "sports", 25, 1290, 900, "🚲"),
]
STAFF = [                                                                               # id, username, name, role, category, still works here
    ("m1", "noura", "Noura", "category_manager", "electronics", True),
    ("m2", "faisal", "Faisal", "category_manager", "grocery", True),
    ("l1", "layla", "Layla", "marketing_lead", None, True),
    ("m3", "omar", "Omar", "category_manager", "electronics", False),
]
POLICY_EDITORS = [("e1", "mona", "Mona")]                                                    # id, username, name
CUSTOMERS = {"c1": ("Sara", "loyal"), "c2": ("Khalid", "new"), "c3": ("Reem", "at risk"), "c4": ("Huda", "new")}
