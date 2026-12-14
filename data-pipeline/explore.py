"""A first look at the raw data, before touching it.  Run: python explore.py

Rule of data work: LOOK before you clean. Every problem you find here becomes
one cleaning step later.
"""

import pandas as pd

# Show every column and a wider screen, so tables are not cut with "...".
pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)

df = pd.read_csv("data/raw_orders.csv")


def section(title):
    print()
    print("=" * 10, title, "=" * 10)


section("1. Size (rows, columns)")
print(df.shape)

section("2. First 8 rows")
print(df.head(8))

section("3. Column types and non-empty counts")
df.info()

section("4. Missing values per column")
print(df.isna().sum())

section("5. Exact duplicate rows")
print(df.duplicated().sum())

section("6. The different spellings of country")
print(df["country"].value_counts(dropna=False))

section("7. The different spellings of status")
print(df["status"].value_counts(dropna=False))

section("8. Numeric columns: summary")
print(df[["quantity", "discount_percent"]].describe())

section("9. Dates that are NOT in the 2024-05-17 style")
looks_like_iso = df["order_date"].str.match(r"^\d{4}-\d{2}-\d{2}$", na=False)
print(df.loc[~looks_like_iso, "order_date"].head(8))

section("10. Unit prices that are text")
print(df["unit_price"].dtype)
print(df["unit_price"].head(3).tolist())
