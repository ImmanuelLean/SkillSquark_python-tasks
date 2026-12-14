"""Tests for cleaning.py.  Run them with: py -m unittest -v"""

import csv
import io
import random
import unittest
from datetime import date, timedelta

import pandas as pd

import generate_data  # we reuse its spelling lists to prove our cleaning covers them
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


class TestCleanStatus(unittest.TestCase):
    def test_spaces_and_capitals_are_fixed(self):
        messy = pd.Series([" Pending", "SHIPPED", "delivered", "Returned "])
        self.assertEqual(
            clean_status(messy).tolist(),
            ["Pending", "Shipped", "Delivered", "Returned"],
        )

    def test_american_spelling_becomes_cancelled(self):
        messy = pd.Series(["Canceled", "canceled", "CANCELLED"])
        self.assertEqual(clean_status(messy).tolist(), ["Cancelled"] * 3)

    def test_missing_values_stay_missing(self):
        result = clean_status(pd.Series(["Shipped", None]))
        self.assertEqual(result.isna().tolist(), [False, True])

    def test_unknown_status_raises_error_when_strict(self):
        with self.assertRaises(ValueError):
            clean_status(pd.Series(["Shipped", "Lost in space"]))

    def test_unknown_status_is_kept_when_not_strict(self):
        result = clean_status(pd.Series(["Lost in space"]), strict=False)
        self.assertEqual(result.tolist(), ["Lost In Space"])

    def test_original_series_is_not_changed(self):
        original = pd.Series([" shipped "])
        clean_status(original)
        self.assertEqual(original.tolist(), [" shipped "])

    def test_every_spelling_the_generator_can_make_is_understood(self):
        for standard, spellings in generate_data.STATUSES.items():
            cleaned = clean_status(pd.Series(spellings))
            self.assertEqual(cleaned.tolist(), [standard] * len(spellings))


class TestCleanCountry(unittest.TestCase):
    def test_different_spellings_become_one_name(self):
        messy = pd.Series(["UK", "uk", "Great Britain", " United Kingdom"])
        self.assertEqual(clean_country(messy).tolist(), ["United Kingdom"] * 4)

    def test_codes_and_names_are_understood(self):
        messy = pd.Series(["USA", "U.S.A.", "DE", "Brasil", "IN"])
        self.assertEqual(
            clean_country(messy).tolist(),
            ["United States", "United States", "Germany", "Brazil", "India"],
        )

    def test_missing_values_stay_missing(self):
        result = clean_country(pd.Series(["Canada", None]))
        self.assertEqual(result.isna().tolist(), [False, True])

    def test_unknown_country_raises_error_when_strict(self):
        with self.assertRaises(ValueError):
            clean_country(pd.Series(["Canada", "Atlantis"]))

    def test_unknown_country_becomes_missing_when_not_strict(self):
        result = clean_country(pd.Series(["Atlantis"]), strict=False)
        self.assertTrue(result.isna().all())

    def test_original_series_is_not_changed(self):
        original = pd.Series([" UK "])
        clean_country(original)
        self.assertEqual(original.tolist(), [" UK "])

    def test_every_spelling_the_generator_can_make_is_understood(self):
        for standard, spellings in generate_data.COUNTRIES.items():
            cleaned = clean_country(pd.Series(spellings))
            self.assertEqual(cleaned.tolist(), [standard] * len(spellings))


class TestCleanCustomerName(unittest.TestCase):
    def test_extra_spaces_are_removed(self):
        messy = pd.Series(["  Mason   Wilson ", "Ava  Smith"])
        self.assertEqual(clean_customer_name(messy).tolist(), ["Mason Wilson", "Ava Smith"])

    def test_capitals_are_fixed(self):
        messy = pd.Series(["SOPHIA SMITH", "isabella smith"])
        self.assertEqual(clean_customer_name(messy).tolist(), ["Sophia Smith", "Isabella Smith"])

    def test_missing_values_stay_missing(self):
        result = clean_customer_name(pd.Series(["Ava Smith", None]))
        self.assertEqual(result.isna().tolist(), [False, True])

    def test_original_series_is_not_changed(self):
        original = pd.Series(["  ava   SMITH "])
        clean_customer_name(original)
        self.assertEqual(original.tolist(), ["  ava   SMITH "])

    def test_every_messy_version_the_generator_can_make_is_understood(self):
        # The generator makes names SHOUTING, whispering, or padded with spaces.
        for first in generate_data.FIRST_NAMES:
            for last in generate_data.LAST_NAMES:
                clean = first + " " + last
                versions = pd.Series([clean.upper(), clean.lower(), "  " + clean + "  "])
                self.assertEqual(clean_customer_name(versions).tolist(), [clean] * 3)


class TestCleanEmail(unittest.TestCase):
    def test_spaces_and_capitals_are_fixed(self):
        messy = pd.Series(["  Ann.Lee@Example.COM "])
        self.assertEqual(clean_email(messy).tolist(), ["ann.lee@example.com"])

    def test_missing_values_stay_missing(self):
        result = clean_email(pd.Series(["ann@example.com", None]))
        self.assertEqual(result.isna().tolist(), [False, True])

    def test_email_without_at_sign_becomes_missing(self):
        self.assertTrue(clean_email(pd.Series(["mason.thomas99example.com"])).isna().all())

    def test_email_with_two_at_signs_becomes_missing(self):
        self.assertTrue(clean_email(pd.Series(["a@b@c.com", "a@@b.com"])).isna().all())

    def test_email_without_a_dot_after_the_at_becomes_missing(self):
        self.assertTrue(clean_email(pd.Series(["ann@example"])).isna().all())

    def test_email_with_a_space_inside_becomes_missing(self):
        self.assertTrue(clean_email(pd.Series(["ann lee@example.com"])).isna().all())

    def test_nothing_before_the_at_becomes_missing(self):
        self.assertTrue(clean_email(pd.Series(["@example.com"])).isna().all())

    def test_original_series_is_not_changed(self):
        original = pd.Series([" ANN@Example.com "])
        clean_email(original)
        self.assertEqual(original.tolist(), [" ANN@Example.com "])

    def test_emails_the_generator_makes_are_valid_and_broken_ones_are_caught(self):
        for first in generate_data.FIRST_NAMES:
            for last in generate_data.LAST_NAMES:
                for number in (0, 7, 99):
                    good = first.lower() + "." + last.lower() + str(number) + "@example.com"
                    broken = good.replace("@", "")  # how the generator breaks an email
                    result = clean_email(pd.Series([good, broken]))
                    self.assertEqual(result.isna().tolist(), [False, True])


class TestCleanUnitPrice(unittest.TestCase):
    def test_dollar_sign_is_removed(self):
        self.assertEqual(clean_unit_price(pd.Series(["$24.99", "9.16"])).tolist(), [24.99, 9.16])

    def test_thousands_comma_and_spaces_are_handled(self):
        self.assertEqual(clean_unit_price(pd.Series(["$1,234.50", " 12.5 "])).tolist(), [1234.5, 12.5])

    def test_result_is_a_number_column(self):
        self.assertTrue(pd.api.types.is_float_dtype(clean_unit_price(pd.Series(["$1.00"]))))

    def test_zero_and_negative_prices_become_missing(self):
        self.assertTrue(clean_unit_price(pd.Series(["0", "-3", "$0"])).isna().all())

    def test_text_that_is_not_a_number_becomes_missing(self):
        self.assertTrue(clean_unit_price(pd.Series(["abc", "not available", "N/A"])).isna().all())

    def test_missing_values_stay_missing(self):
        result = clean_unit_price(pd.Series(["$5.00", None]))
        self.assertEqual(result.isna().tolist(), [False, True])

    def test_a_column_that_is_already_numbers_also_works(self):
        self.assertEqual(clean_unit_price(pd.Series([9.99, 0.0])).isna().tolist(), [False, True])

    def test_original_series_is_not_changed(self):
        original = pd.Series(["$5.00"])
        clean_unit_price(original)
        self.assertEqual(original.tolist(), ["$5.00"])


class TestCleanQuantity(unittest.TestCase):
    def test_normal_quantities_are_kept(self):
        self.assertEqual(clean_quantity(pd.Series([1, 5, 10])).tolist(), [1, 5, 10])

    def test_negative_zero_and_huge_become_missing(self):
        self.assertTrue(clean_quantity(pd.Series([-5, 0, 9999])).isna().all())

    def test_the_edges_of_the_range(self):
        result = clean_quantity(pd.Series([1, 1000, 1001]))
        self.assertEqual(result.isna().tolist(), [False, False, True])

    def test_fractions_become_missing(self):
        self.assertTrue(clean_quantity(pd.Series([2.5])).isna().all())

    def test_missing_values_stay_missing(self):
        result = clean_quantity(pd.Series([3, None]))
        self.assertEqual(result.isna().tolist(), [False, True])

    def test_numbers_written_as_text_are_understood(self):
        self.assertEqual(clean_quantity(pd.Series(["4"])).tolist(), [4])

    def test_original_series_is_not_changed(self):
        original = pd.Series([-5, 3])
        clean_quantity(original)
        self.assertEqual(original.tolist(), [-5, 3])


class TestCleanDiscount(unittest.TestCase):
    def test_normal_discounts_are_kept(self):
        self.assertEqual(clean_discount(pd.Series([0, 5, 20, 7.5])).tolist(), [0, 5, 20, 7.5])

    def test_the_edges_of_the_range(self):
        result = clean_discount(pd.Series([0, 100, 101, -1]))
        self.assertEqual(result.isna().tolist(), [False, False, True, True])

    def test_over_one_hundred_percent_becomes_missing(self):
        self.assertTrue(clean_discount(pd.Series([150])).isna().all())

    def test_missing_stays_missing_and_is_not_turned_into_zero(self):
        result = clean_discount(pd.Series([10, None]))
        self.assertTrue(result.isna().tolist() == [False, True])


class TestCleanOrderDate(unittest.TestCase):
    def test_year_first_dates_are_read(self):
        result = clean_order_date(pd.Series(["2024-06-11"]))
        self.assertEqual(result.tolist(), [pd.Timestamp(2024, 6, 11)])

    def test_slash_dates_are_read_day_first(self):
        # The rule we documented: 09/06/2024 is 9 June, not 6 September.
        result = clean_order_date(pd.Series(["09/06/2024", "22/06/2024"]))
        self.assertEqual(result.tolist(), [pd.Timestamp(2024, 6, 9), pd.Timestamp(2024, 6, 22)])

    def test_dates_with_a_month_name_are_read(self):
        result = clean_order_date(pd.Series(["April 23, 2024"]))
        self.assertEqual(result.tolist(), [pd.Timestamp(2024, 4, 23)])

    def test_all_three_formats_in_one_column(self):
        mixed = pd.Series(["2024-06-11", "11/06/2024", "June 11, 2024"])
        self.assertEqual(clean_order_date(mixed).tolist(), [pd.Timestamp(2024, 6, 11)] * 3)

    def test_outer_spaces_are_ignored(self):
        result = clean_order_date(pd.Series(["  2024-06-11 "]))
        self.assertEqual(result.tolist(), [pd.Timestamp(2024, 6, 11)])

    def test_text_that_is_not_a_date_becomes_missing(self):
        self.assertTrue(clean_order_date(pd.Series(["not available", "yesterday"])).isna().all())

    def test_impossible_dates_become_missing(self):
        self.assertTrue(clean_order_date(pd.Series(["31/02/2024", "2024-13-01"])).isna().all())

    def test_missing_values_stay_missing(self):
        result = clean_order_date(pd.Series(["2024-06-11", None]))
        self.assertEqual(result.isna().tolist(), [False, True])

    def test_result_is_a_date_column(self):
        result = clean_order_date(pd.Series(["2024-06-11"]))
        self.assertTrue(pd.api.types.is_datetime64_any_dtype(result))

    def test_original_series_is_not_changed(self):
        original = pd.Series(["09/06/2024"])
        clean_order_date(original)
        self.assertEqual(original.tolist(), ["09/06/2024"])

    def test_every_date_the_generator_can_write_is_read_back_correctly(self):
        # Same three formats as generate_data.format_date, for every day in the range.
        for offset in range(731):
            day = date(2024, 1, 1) + timedelta(days=offset)
            writings = pd.Series([
                day.strftime("%Y-%m-%d"),
                day.strftime("%d/%m/%Y"),
                day.strftime("%B %d, %Y"),
            ])
            self.assertEqual(clean_order_date(writings).tolist(), [pd.Timestamp(day)] * 3)


class TestDropDuplicateRows(unittest.TestCase):
    def make_table(self):
        return pd.DataFrame({
            "order_id": ["A1", "A1", "A2", "A2", "A3"],
            "name": ["Ava", "Ava", "Ben", "Ben", "Cy"],
            "quantity": [2, 2, None, None, 5],
        })

    def test_exact_copies_are_removed_and_one_is_kept(self):
        result = drop_duplicate_rows(self.make_table())
        self.assertEqual(result["order_id"].tolist(), ["A1", "A2", "A3"])

    def test_rows_that_differ_in_one_column_are_both_kept(self):
        table = pd.DataFrame({"order_id": ["A1", "A1"], "quantity": [2, 3]})
        self.assertEqual(len(drop_duplicate_rows(table)), 2)

    def test_missing_values_count_as_equal(self):
        # Rows A2 and A2 both have a missing quantity, and still count as copies.
        result = drop_duplicate_rows(self.make_table())
        self.assertEqual(result["order_id"].tolist().count("A2"), 1)

    def test_rows_are_renumbered_without_gaps(self):
        result = drop_duplicate_rows(self.make_table())
        self.assertEqual(result.index.tolist(), [0, 1, 2])

    def test_original_table_is_not_changed(self):
        table = self.make_table()
        drop_duplicate_rows(table)
        self.assertEqual(len(table), 5)

    def test_order_matters_clean_first_then_remove_duplicates(self):
        table = pd.DataFrame({"order_id": ["A1", "A1"], "name": ["Ava Smith", "AVA SMITH"]})
        # Before cleaning, the two rows look different, so both would survive...
        self.assertEqual(len(drop_duplicate_rows(table)), 2)
        # ...after cleaning, they are identical, so one is removed.
        table["name"] = clean_customer_name(table["name"])
        self.assertEqual(len(drop_duplicate_rows(table)), 1)


class TestCheckUniqueOrderIds(unittest.TestCase):
    def test_unique_ids_pass_without_an_error(self):
        check_unique_order_ids(pd.DataFrame({"order_id": ["A1", "A2", "A3"]}))

    def test_a_repeated_id_raises_an_error(self):
        table = pd.DataFrame({"order_id": ["A1", "A2", "A1"], "quantity": [1, 2, 9]})
        with self.assertRaises(ValueError):
            check_unique_order_ids(table)

    def test_the_error_names_the_repeated_id(self):
        table = pd.DataFrame({"order_id": ["A1", "A2", "A1"]})
        with self.assertRaises(ValueError) as context:
            check_unique_order_ids(table)
        self.assertIn("A1", str(context.exception))


def make_generated_table(rows):
    """Build a messy table the same way the real file is made: write a CSV, read it back."""
    rng = random.Random(7)
    buffer = io.StringIO()  # an in-memory "file"
    writer = csv.DictWriter(buffer, fieldnames=generate_data.FIELDS)
    writer.writeheader()
    for number in range(1, rows + 1):
        writer.writerow(generate_data.make_messy(rng, generate_data.make_clean_order(rng, number)))
    buffer.seek(0)
    return pd.read_csv(buffer)


class TestCleanOrders(unittest.TestCase):
    def make_raw(self):
        # Row 0 and row 1 are exact copies. Row 2 is full of problems.
        return pd.DataFrame({
            "order_id": ["ORD-1", "ORD-1", "ORD-2"],
            "order_date": ["2024-06-11", "2024-06-11", "09/06/2024"],
            "customer_name": ["  ava   SMITH", "  ava   SMITH", "BEN CRUZ"],
            "email": ["Ava@Example.com", "Ava@Example.com", "bad-email"],
            "country": ["uk", "uk", "USA"],
            "product": ["Mouse", "Mouse", "Lamp"],
            "category": ["Electronics", "Electronics", "Home"],
            "quantity": [2, 2, -5],
            "unit_price": ["$9.99", "$9.99", "0"],
            "discount_percent": [10, 10, 150],
            "status": ["shipped ", "shipped ", "CANCELED"],
        })

    def test_returns_a_table_and_a_report(self):
        cleaned, report = clean_orders(self.make_raw())
        self.assertIsInstance(cleaned, pd.DataFrame)
        self.assertIsInstance(report, dict)

    def test_repeated_rows_are_removed(self):
        cleaned, report = clean_orders(self.make_raw())
        self.assertEqual(cleaned["order_id"].tolist(), ["ORD-1", "ORD-2"])
        self.assertEqual(report["rows_before"], 3)
        self.assertEqual(report["duplicates_removed"], 1)
        self.assertEqual(report["rows_after"], 2)

    def test_every_column_is_cleaned(self):
        cleaned, _ = clean_orders(self.make_raw())
        first = cleaned.iloc[0]
        self.assertEqual(first["order_date"], pd.Timestamp(2024, 6, 11))
        self.assertEqual(first["customer_name"], "Ava Smith")
        self.assertEqual(first["email"], "ava@example.com")
        self.assertEqual(first["country"], "United Kingdom")
        self.assertEqual(first["quantity"], 2)
        self.assertEqual(first["unit_price"], 9.99)
        self.assertEqual(first["status"], "Shipped")

    def test_bad_values_in_the_messy_row_become_missing(self):
        cleaned, _ = clean_orders(self.make_raw())
        second = cleaned.iloc[1]
        self.assertEqual(second["order_date"], pd.Timestamp(2024, 6, 9))  # day first
        self.assertEqual(second["country"], "United States")
        self.assertEqual(second["status"], "Cancelled")
        for column in ["email", "quantity", "unit_price", "discount_percent"]:
            self.assertTrue(pd.isna(second[column]), column)

    def test_the_report_counts_blanked_values(self):
        _, report = clean_orders(self.make_raw())
        blanked = report["values_blanked"]
        for column in ["email", "quantity", "unit_price", "discount_percent"]:
            self.assertEqual(blanked[column], 1, column)
        self.assertEqual(blanked["status"], 0)
        self.assertEqual(blanked["country"], 0)

    def test_a_missing_column_is_reported_by_name(self):
        raw = self.make_raw().drop(columns=["email", "status"])
        with self.assertRaises(ValueError) as context:
            clean_orders(raw)
        self.assertIn("email", str(context.exception))
        self.assertIn("status", str(context.exception))

    def test_the_original_table_is_not_changed(self):
        raw = self.make_raw()
        clean_orders(raw)
        self.assertEqual(len(raw), 3)
        self.assertEqual(raw["status"].tolist(), ["shipped ", "shipped ", "CANCELED"])

    def test_a_repeated_order_id_with_different_content_stops_the_run(self):
        raw = self.make_raw()
        raw.loc[2, "order_id"] = "ORD-1"  # now ORD-1 appears with two DIFFERENT contents
        with self.assertRaises(ValueError):
            clean_orders(raw)

    def test_a_whole_generated_table_is_cleaned_without_errors(self):
        # An integration test: many pieces working together on realistic messy data.
        raw = make_generated_table(3000)
        cleaned, report = clean_orders(raw)
        self.assertEqual(list(cleaned.columns), list(raw.columns))
        self.assertTrue(cleaned["order_id"].is_unique)
        self.assertEqual(report["rows_after"], 3000)  # the generator made 3000 orders
        self.assertTrue(pd.api.types.is_datetime64_any_dtype(cleaned["order_date"]))
        self.assertTrue(pd.api.types.is_float_dtype(cleaned["unit_price"]))
        self.assertLessEqual(cleaned["quantity"].max(), 10)
        self.assertGreaterEqual(cleaned["quantity"].min(), 1)
        self.assertLessEqual(cleaned["discount_percent"].max(), 20)


if __name__ == "__main__":
    unittest.main()
