"""Tests for transform.py.  Run them with: py -m unittest -v"""

import unittest

import pandas as pd

from cleaning import clean_orders
from test_cleaning import make_generated_table  # reuse the helper that builds messy data
from transform import SALE_STATUSES, add_columns, summarize_sales


def make_cleaned_table():
    """A small, already-cleaned table in the shape add_columns expects."""
    return pd.DataFrame({
        "order_date": pd.to_datetime(["2024-06-11", "2024-06-20", "2024-07-01", None]),
        "quantity": [2.0, 1.0, 3.0, 4.0],
        "unit_price": [10.0, 20.0, 5.0, 2.5],
        "discount_percent": [25.0, 0.0, None, 10.0],
        "status": ["Shipped", "Delivered", "Pending", "Cancelled"],
        "country": ["Germany", "Germany", "France", None],
    })


class TestAddColumns(unittest.TestCase):
    def setUp(self):
        self.result = add_columns(make_cleaned_table())

    def test_gross_amount_is_quantity_times_price(self):
        self.assertEqual(self.result["gross_amount"].tolist(), [20.0, 20.0, 15.0, 10.0])

    def test_net_amount_takes_the_discount_off(self):
        self.assertEqual(self.result["net_amount"].iloc[0], 15.0)   # 20 less 25%
        self.assertEqual(self.result["net_amount"].iloc[1], 20.0)   # 0% discount
        self.assertEqual(self.result["net_amount"].iloc[3], 9.0)    # 10 less 10%

    def test_a_missing_discount_makes_net_missing_but_gross_stays(self):
        self.assertTrue(pd.isna(self.result["net_amount"].iloc[2]))
        self.assertEqual(self.result["gross_amount"].iloc[2], 15.0)

    def test_a_missing_quantity_or_price_makes_the_amounts_missing(self):
        table = make_cleaned_table()
        table.loc[0, "quantity"] = None
        table.loc[1, "unit_price"] = None
        result = add_columns(table)
        self.assertTrue(result.loc[[0, 1], ["gross_amount", "net_amount"]].isna().all().all())

    def test_amounts_are_rounded_to_cents(self):
        table = make_cleaned_table()
        table.loc[0, ["quantity", "unit_price", "discount_percent"]] = [3.0, 3.33, 33.3]
        result = add_columns(table)
        self.assertEqual(result["gross_amount"].iloc[0], 9.99)
        self.assertEqual(result["net_amount"].iloc[0], 6.66)

    def test_year_month_is_text_and_missing_dates_stay_missing(self):
        self.assertEqual(self.result["year_month"].iloc[:3].tolist(), ["2024-06", "2024-06", "2024-07"])
        self.assertTrue(pd.isna(self.result["year_month"].iloc[3]))

    def test_only_shipped_and_delivered_count_as_sales(self):
        self.assertEqual(self.result["counts_as_sale"].tolist(), [True, True, False, False])
        self.assertEqual(SALE_STATUSES, {"Shipped", "Delivered"})

    def test_the_original_table_is_not_changed(self):
        table = make_cleaned_table()
        add_columns(table)
        self.assertEqual(list(table.columns), list(make_cleaned_table().columns))


class TestSummarizeSales(unittest.TestCase):
    def make_table(self):
        table = pd.DataFrame({
            "order_date": pd.to_datetime(["2024-06-11", "2024-06-20", "2024-07-01", "2024-07-02", "2024-07-03"]),
            "quantity": [2.0, 1.0, 3.0, 4.0, 1.0],
            "unit_price": [10.0, 20.0, 5.0, 2.5, 8.0],
            "discount_percent": [25.0, 0.0, None, 10.0, 0.0],
            "status": ["Shipped", "Delivered", "Shipped", "Cancelled", "Delivered"],
            "country": ["Germany", "Germany", "France", "France", None],
        })
        return add_columns(table)

    def test_one_row_per_country_with_the_right_totals(self):
        summary = summarize_sales(self.make_table(), "country").set_index("country")
        self.assertEqual(summary.loc["Germany", "orders"], 2)
        self.assertEqual(summary.loc["Germany", "units_sold"], 3)
        self.assertEqual(summary.loc["Germany", "net_revenue"], 35.0)   # 15 + 20

    def test_cancelled_orders_are_left_out(self):
        summary = summarize_sales(self.make_table(), "country").set_index("country")
        # France has two rows, but one is Cancelled, so only one order counts.
        self.assertEqual(summary.loc["France", "orders"], 1)

    def test_sales_with_a_missing_amount_are_counted_and_flagged(self):
        summary = summarize_sales(self.make_table(), "country").set_index("country")
        self.assertEqual(summary.loc["France", "orders_missing_amount"], 1)
        self.assertEqual(summary.loc["France", "net_revenue"], 0.0)

    def test_an_unknown_country_gets_a_label_instead_of_vanishing(self):
        summary = summarize_sales(self.make_table(), "country").set_index("country")
        self.assertEqual(summary.loc["Unknown", "orders"], 1)

    def test_the_totals_add_up_to_all_sales(self):
        table = self.make_table()
        summary = summarize_sales(table, "country")
        self.assertEqual(summary["orders"].sum(), table["counts_as_sale"].sum())

    def test_it_also_works_by_month(self):
        summary = summarize_sales(self.make_table(), "year_month").set_index("year_month")
        self.assertEqual(summary.loc["2024-06", "orders"], 2)
        self.assertEqual(summary.loc["2024-07", "orders"], 2)

    def test_the_input_table_is_not_changed(self):
        table = self.make_table()
        columns_before = list(table.columns)
        summarize_sales(table, "country")
        self.assertEqual(list(table.columns), columns_before)

    def test_on_a_whole_generated_table_the_totals_reconcile(self):
        cleaned, _ = clean_orders(make_generated_table(3000))
        table = add_columns(cleaned)
        for column in ["country", "category", "year_month"]:
            summary = summarize_sales(table, column)
            self.assertEqual(summary["orders"].sum(), table["counts_as_sale"].sum(), column)
            expected = round(table.loc[table["counts_as_sale"], "net_amount"].sum(), 2)
            self.assertAlmostEqual(summary["net_revenue"].sum(), expected, places=2)


if __name__ == "__main__":
    unittest.main()
