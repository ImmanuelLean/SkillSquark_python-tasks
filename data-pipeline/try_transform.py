"""Clean the raw orders, add the new columns, and show summaries.

Run it with:  py try_transform.py
The raw file is only READ here. Nothing is written back to it.
"""

import pandas as pd

from cleaning import clean_orders
from transform import add_columns, summarize_sales

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)

raw = pd.read_csv("data/raw_orders.csv")
cleaned, report = clean_orders(raw)
table = add_columns(cleaned)

print("=== the new columns (first 6 rows) ===")
print(table[["quantity", "unit_price", "discount_percent", "gross_amount",
             "net_amount", "year_month", "status", "counts_as_sale"]].head(6))

print()
print("Rows in the table:        ", len(table))
print("Rows that count as sales: ", table["counts_as_sale"].sum())
print("Sales with an unknown net amount:",
      (table["counts_as_sale"] & table["net_amount"].isna()).sum())

print()
print("=== sales by country ===")
by_country = summarize_sales(table, "country")
print(by_country.sort_values("net_revenue", ascending=False).to_string(index=False))

print()
print("=== sales by category ===")
print(summarize_sales(table, "category").to_string(index=False))

print()
print("=== sales by month (first 6 and last 3) ===")
by_month = summarize_sales(table, "year_month")
print(by_month.head(6).to_string(index=False))
print(by_month.tail(3).to_string(index=False))

print()
print("=== reconciliation: every summary must add up to the same totals ===")
for column in ["country", "category", "year_month"]:
    summary = summarize_sales(table, column)
    print(column + ": orders", summary["orders"].sum(),
          "| revenue", round(summary["net_revenue"].sum(), 2))
