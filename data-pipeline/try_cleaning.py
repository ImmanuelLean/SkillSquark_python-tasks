"""Run the cleaning functions on the real data and show before/after.

Run it with:  py try_cleaning.py
The raw file is only READ here. Nothing is written back to it.
"""

import pandas as pd

from cleaning import (
    check_unique_order_ids,
    clean_country,
    clean_customer_name,
    clean_discount,
    clean_email,
    clean_order_date,
    clean_orders,
    clean_quantity,
    clean_status,
    clean_unit_price,
    drop_duplicate_rows,
)

df = pd.read_csv("data/raw_orders.csv")

print("=== status ===")
print("distinct spellings before:", df["status"].nunique())
cleaned_status = clean_status(df["status"])
print("distinct spellings after: ", cleaned_status.nunique())
print(cleaned_status.value_counts())

print()
print("=== country ===")
print("distinct spellings before:", df["country"].nunique())
cleaned_country = clean_country(df["country"])
print("distinct spellings after: ", cleaned_country.nunique())
print(cleaned_country.value_counts(dropna=False))

print()
print("=== customer_name ===")
print("distinct names before:", df["customer_name"].nunique())
cleaned_name = clean_customer_name(df["customer_name"])
print("distinct names after: ", cleaned_name.nunique())
print(cleaned_name.head(8).tolist())

print()
print("=== email ===")
cleaned_email = clean_email(df["email"])
print("before:", df["email"].head(8).tolist())
print("after: ", cleaned_email.head(8).tolist())

print()
print("=== unit_price ===")
print("type before:", df["unit_price"].dtype, "  first values:", df["unit_price"].head(3).tolist())
cleaned_price = clean_unit_price(df["unit_price"])
print("type after: ", cleaned_price.dtype, " first values:", cleaned_price.head(3).tolist())
print(cleaned_price.describe())

print()
print("=== quantity ===")
cleaned_quantity = clean_quantity(df["quantity"])
print("smallest/largest before:", df["quantity"].min(), df["quantity"].max())
print("smallest/largest after: ", cleaned_quantity.min(), cleaned_quantity.max())

print()
print("=== discount_percent ===")
cleaned_discount = clean_discount(df["discount_percent"])
print("smallest/largest before:", df["discount_percent"].min(), df["discount_percent"].max())
print("smallest/largest after: ", cleaned_discount.min(), cleaned_discount.max())

print()
print("=== order_date ===")
print("type before:", df["order_date"].dtype)
cleaned_date = clean_order_date(df["order_date"])
print("type after: ", cleaned_date.dtype)
print("earliest and latest date:", cleaned_date.min().date(), cleaned_date.max().date())
unrecognised = df.loc[cleaned_date.isna() & df["order_date"].notna(), "order_date"]
print("texts that were NOT recognised as dates (must only be 'not available'):")
print(unrecognised.value_counts())

print()
print("=== duplicates ===")
# Put every cleaned column into a copy of the table, then remove repeated rows.
cleaned_table = df.copy()
cleaned_table["status"] = cleaned_status
cleaned_table["country"] = cleaned_country
cleaned_table["customer_name"] = cleaned_name
cleaned_table["email"] = cleaned_email
cleaned_table["unit_price"] = cleaned_price
cleaned_table["quantity"] = cleaned_quantity
cleaned_table["discount_percent"] = cleaned_discount
cleaned_table["order_date"] = cleaned_date
print("rows before:                           ", len(df))
print("exact duplicate rows in the raw table: ", df.duplicated().sum())
print("exact duplicate rows after cleaning:   ", cleaned_table.duplicated().sum())
final_table = drop_duplicate_rows(cleaned_table)
print("rows after removing duplicates:        ", len(final_table))
check_unique_order_ids(final_table)  # raises an error if any order_id repeats
print("every order_id is unique:               yes")

print()
print("Tidying rules must NOT change how many values are missing (nothing lost or invented):")
print("status:  ", df["status"].isna().sum(), cleaned_status.isna().sum())
print("country: ", df["country"].isna().sum(), cleaned_country.isna().sum())
print("name:    ", df["customer_name"].isna().sum(), cleaned_name.isna().sum())

print()
print("Validation rules DO turn bad values into missing. We report exactly how many:")
checks = [
    ("email", df["email"], cleaned_email),
    ("unit_price", df["unit_price"], cleaned_price),
    ("quantity", df["quantity"], cleaned_quantity),
    ("discount_percent", df["discount_percent"], cleaned_discount),
    ("order_date", df["order_date"], cleaned_date),
]
for label, before, after in checks:
    missing_before = before.isna().sum()
    missing_after = after.isna().sum()
    print(label + ": missing", missing_before, "->", missing_after,
          "(" + str(missing_after - missing_before) + " invalid values blanked)")

print()
print("=== the whole table at once: clean_orders() ===")
final, report = clean_orders(df)
print("rows before:        ", report["rows_before"])
print("duplicates removed: ", report["duplicates_removed"])
print("rows after:         ", report["rows_after"])
print("values blanked per column:")
for column, count in report["values_blanked"].items():
    print("  ", column + ":", count)
print("same result as the step-by-step version above:", final.equals(final_table))
# Show every column on one line, as in explore.py.
pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)
print(final.dtypes)
print(final.head(5))
