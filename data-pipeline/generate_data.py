"""Create a deliberately messy sales dataset for the data-cleaning project.

Real data is rarely clean, so this script injects realistic problems on purpose:
missing values, duplicates, inconsistent spelling, mixed date formats, numbers
stored as text, and impossible values.

It uses only the standard library, writes one row at a time (so it never holds the
whole file in memory), and uses a fixed seed, so everyone gets the SAME file.

Run it with:  python generate_data.py
"""

import csv
import random
from datetime import date, timedelta
from pathlib import Path

ROWS = 250_000   # number of orders before duplicates are added
SEED = 42        # same seed = same data every time (reproducibility)
OUTPUT_FILE = Path("data") / "raw_orders.csv"

FIELDS = [
    "order_id", "order_date", "customer_name", "email", "country",
    "product", "category", "quantity", "unit_price", "discount_percent", "status",
]

FIRST_NAMES = ["Ava", "Liam", "Noah", "Emma", "Olivia", "Ethan", "Sophia", "Mason",
               "Isabella", "Lucas", "Mia", "Amir"]
LAST_NAMES = ["Smith", "Johnson", "Brown", "Garcia", "Miller", "Davis", "Wilson",
              "Moore", "Taylor", "Anderson", "Thomas", "Khan"]

# The clean country name, followed by the messy ways people might type it.
COUNTRIES = {
    "United States": ["United States", "USA", "usa", "U.S.A.", "US", "United States "],
    "United Kingdom": ["United Kingdom", "UK", "uk", "Great Britain", " United Kingdom"],
    "Germany": ["Germany", "germany", "DE", "GERMANY"],
    "France": ["France", "france", "FR", "France "],
    "Canada": ["Canada", "canada", "CA", "CANADA"],
    "Australia": ["Australia", "australia", "AU"],
    "India": ["India", "india", "IN", "INDIA "],
    "Brazil": ["Brazil", "brazil", "Brasil", "BR"],
}

# (product, category, typical price)
PRODUCTS = [
    ("Wireless Mouse", "Electronics", 24.99),
    ("Mechanical Keyboard", "Electronics", 89.50),
    ("USB-C Cable", "Electronics", 9.99),
    ("Headphones", "Electronics", 129.00),
    ("Webcam", "Electronics", 59.90),
    ("Laptop Stand", "Accessories", 34.00),
    ("Backpack", "Accessories", 49.99),
    ("Notebook", "Stationery", 4.75),
    ("Desk Lamp", "Home", 29.90),
    ("Water Bottle", "Home", 14.25),
]

STATUSES = {
    "Shipped": ["Shipped", "shipped", "SHIPPED", "Shipped "],
    "Delivered": ["Delivered", "delivered", "DELIVERED"],
    "Cancelled": ["Cancelled", "canceled", "CANCELLED", "Canceled"],
    "Pending": ["Pending", "pending", " Pending"],
    "Returned": ["Returned", "returned", "RETURNED"],
}


# --- Small helpers. We only use rng.random(), because Python guarantees that this
# one function gives the same numbers for the same seed in every Python version. ---

def pick(rng, items):
    """Choose one item from a list."""
    return items[int(rng.random() * len(items))]


def chance(rng, probability):
    """Return True about `probability` of the time (0.05 means 5%)."""
    return rng.random() < probability


def make_clean_order(rng, number):
    """Build one perfectly clean order as a dictionary."""
    first = pick(rng, FIRST_NAMES)
    last = pick(rng, LAST_NAMES)
    product, category, base_price = pick(rng, PRODUCTS)
    order_date = date(2024, 1, 1) + timedelta(days=int(rng.random() * 730))
    return {
        "order_id": "ORD-" + str(number).zfill(6),  # zfill pads with zeros: 7 -> 000007
        "order_date": order_date,
        "customer_name": first + " " + last,
        "email": first.lower() + "." + last.lower() + str(int(rng.random() * 100)) + "@example.com",
        "country": pick(rng, list(COUNTRIES)),
        "product": product,
        "category": category,
        "quantity": int(rng.random() * 10) + 1,
        "unit_price": round(base_price * (0.9 + rng.random() * 0.2), 2),
        "discount_percent": pick(rng, [0, 0, 0, 5, 10, 15, 20]),
        "status": pick(rng, list(STATUSES)),
    }


def format_date(rng, the_date):
    """Write a date in one of several formats, or break it."""
    roll = rng.random()
    if roll < 0.60:
        return the_date.strftime("%Y-%m-%d")       # 2025-03-14
    if roll < 0.80:
        return the_date.strftime("%d/%m/%Y")       # 14/03/2025 (day first!)
    if roll < 0.90:
        return the_date.strftime("%B %d, %Y")      # March 14, 2025
    if roll < 0.95:
        return ""                                  # missing
    return "not available"                         # text where a date should be


def make_messy(rng, clean):
    """Turn a clean order into a messy one, the way real data usually looks."""
    row = dict(clean)
    row["order_date"] = format_date(rng, clean["order_date"])

    # Customer name: missing, SHOUTING, whispering, or extra spaces.
    roll = rng.random()
    if roll < 0.03:
        row["customer_name"] = ""
    elif roll < 0.18:
        row["customer_name"] = clean["customer_name"].upper()
    elif roll < 0.33:
        row["customer_name"] = clean["customer_name"].lower()
    elif roll < 0.43:
        row["customer_name"] = "  " + clean["customer_name"] + "  "

    # Email: missing, or broken (no @ sign).
    roll = rng.random()
    if roll < 0.04:
        row["email"] = ""
    elif roll < 0.07:
        row["email"] = clean["email"].replace("@", "")

    # Country: usually a messy spelling of the right country; sometimes missing.
    if chance(rng, 0.02):
        row["country"] = ""
    else:
        row["country"] = pick(rng, COUNTRIES[clean["country"]])

    # Quantity: missing, negative, or an absurd outlier.
    roll = rng.random()
    if roll < 0.02:
        row["quantity"] = ""
    elif roll < 0.03:
        row["quantity"] = -clean["quantity"]
    elif roll < 0.033:
        row["quantity"] = 9999

    # Unit price: text with a $ sign, missing, "N/A", or zero.
    roll = rng.random()
    if roll < 0.03:
        row["unit_price"] = "$" + str(clean["unit_price"])
    elif roll < 0.05:
        row["unit_price"] = ""
    elif roll < 0.06:
        row["unit_price"] = "N/A"
    elif roll < 0.065:
        row["unit_price"] = 0

    # Discount: missing, or impossible (over 100%).
    roll = rng.random()
    if roll < 0.05:
        row["discount_percent"] = ""
    elif roll < 0.055:
        row["discount_percent"] = 150

    # Status: messy capitals, spaces and spellings.
    if chance(rng, 0.25):
        row["status"] = pick(rng, STATUSES[clean["status"]])

    return row


def main():
    rng = random.Random(SEED)  # our own random generator, started from the seed
    OUTPUT_FILE.parent.mkdir(exist_ok=True)  # create the data/ folder if needed

    total_rows = 0
    # newline="" stops Windows from adding blank lines between CSV rows.
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        for number in range(1, ROWS + 1):
            row = make_messy(rng, make_clean_order(rng, number))
            writer.writerow(row)
            total_rows += 1
            # About 2% of rows get written a second time: exact duplicates.
            if chance(rng, 0.02):
                writer.writerow(row)
                total_rows += 1

    print("Wrote", total_rows, "rows to", OUTPUT_FILE)


if __name__ == "__main__":
    main()
