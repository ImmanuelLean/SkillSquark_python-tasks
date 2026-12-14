"""Transformation: derive new columns and summary tables from the CLEANED orders.

Cleaning fixed what was wrong. Transforming makes the data useful: it adds the
numbers a business actually asks about, such as "how much did we sell, and where?".
"""

import pandas as pd

# Statuses that count as a real sale. Pending orders are not sales yet, and Cancelled
# or Returned orders brought in no revenue. This is a business assumption: the README
# lists it, and changing this one line changes every summary.
SALE_STATUSES = {"Shipped", "Delivered"}


def add_columns(table):
    """Return a copy of the cleaned table with four new columns.

    gross_amount    quantity x unit_price
    net_amount      gross_amount after the discount is taken off
    year_month      the order month as text, like "2024-06" (sorts in time order)
    counts_as_sale  True when the status is one of SALE_STATUSES

    If a number needed for an amount is missing, that amount is missing too.
    We never guess: a missing discount is not turned into 0.
    """
    result = table.copy()  # the cleaned table you pass in is left untouched
    gross = result["quantity"] * result["unit_price"]
    net = gross * (1 - result["discount_percent"] / 100)
    # round(2) keeps cents only, so we never show 19.980000000000001.
    result["gross_amount"] = gross.round(2)
    result["net_amount"] = net.round(2)
    # strftime writes a date as text in the shape we choose; a missing date stays missing.
    result["year_month"] = result["order_date"].dt.strftime("%Y-%m")
    result["counts_as_sale"] = result["status"].isin(SALE_STATUSES)
    return result


def summarize_sales(table, by):
    """Return one row per value of the column `by` (for example "country").

    Columns: orders, units_sold, net_revenue, orders_missing_amount.
    Only rows that count as sales are used. Rows where `by` is missing are grouped
    under the label "Unknown", so the totals still add up to ALL sales.
    net_revenue skips missing amounts, so orders_missing_amount tells you how many
    sales are not included in it.
    """
    # A True/False column can be used to pick rows: this keeps only the sales.
    sales = table[table["counts_as_sale"]]
    # Label only for this summary: the table itself is not changed.
    label = sales[by].fillna("Unknown")
    # assign() returns a copy with one extra column: True where the amount is missing.
    sales = sales.assign(amount_missing=sales["net_amount"].isna())

    grouped = sales.groupby(label)  # one group per label
    summary = pd.DataFrame({
        "orders": grouped.size(),                              # rows in each group
        "units_sold": grouped["quantity"].sum().astype(int),   # missing values are skipped
        "net_revenue": grouped["net_amount"].sum().round(2),
        "orders_missing_amount": grouped["amount_missing"].sum().astype(int),
    })
    return summary.reset_index()  # turn the group labels into a normal column
