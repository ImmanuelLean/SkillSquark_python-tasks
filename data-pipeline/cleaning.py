"""Cleaning functions for the sales data.

Each function takes a pandas Series (one column) and returns a NEW, cleaned Series.
They never print and never change the Series you give them, which makes them easy
to test and to reuse in the pipeline later.
"""

import pandas as pd

# The standard status names we accept after tidying.
VALID_STATUSES = {"Shipped", "Delivered", "Cancelled", "Pending", "Returned"}

# A spelling that survives strip() + title() but still needs a fix.
STATUS_FIXES = {"Canceled": "Cancelled"}

# The ranges we accept. These are business assumptions: the README will list them.
MIN_QUANTITY = 1
MAX_QUANTITY = 1000
MIN_DISCOUNT = 0
MAX_DISCOUNT = 100

# The date formats we understand, tried in this order. Slash dates are read DAY first:
# "09/06/2024" is 9 June 2024. (The data proves it: many slash dates start with a
# number above 12, and none has a second number above 12.) Month names are English.
DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%B %d, %Y"]

# Every spelling we accept for each country, written in lowercase without outer spaces.
# We compare in lowercase, so "UK", "uk" and " Uk " all end up as the key "uk".
COUNTRY_VARIANTS = {
    "United States": ["united states", "usa", "us", "u.s.a."],
    "United Kingdom": ["united kingdom", "uk", "great britain"],
    "Germany": ["germany", "de"],
    "France": ["france", "fr"],
    "Canada": ["canada", "ca"],
    "Australia": ["australia", "au"],
    "India": ["india", "in"],
    "Brazil": ["brazil", "brasil", "br"],
}

# Flip the table above into a lookup: spelling -> standard name.
# {"usa": "United States", "us": "United States", "uk": "United Kingdom", ...}
_COUNTRY_LOOKUP = {}
for _standard, _variants in COUNTRY_VARIANTS.items():
    for _variant in _variants:
        _COUNTRY_LOOKUP[_variant] = _standard


def _complain_about_unknown(unknown_values, label):
    """Stop with a clear message that lists (some of) the values we did not recognise."""
    shown = ", ".join(sorted(str(value) for value in unknown_values)[:10])
    raise ValueError("Unknown " + label + " spellings: " + shown)


def clean_status(series, strict=True):
    """Return the status column with one spelling per status.

    Steps: remove outer spaces, give each word a capital first letter, then fix the
    one spelling title() cannot fix ("Canceled" -> "Cancelled").
    Missing values stay missing. With strict=True, a status we do not know raises
    ValueError instead of slipping through unnoticed.
    """
    cleaned = series.str.strip().str.title().replace(STATUS_FIXES)
    # A value is "unknown" if it is present but not one of the valid statuses.
    unknown = cleaned[cleaned.notna() & ~cleaned.isin(VALID_STATUSES)].unique()
    if strict and len(unknown) > 0:
        _complain_about_unknown(unknown, "status")
    return cleaned


def clean_country(series, strict=True):
    """Return the country column with one standard name per country.

    Every spelling in COUNTRY_VARIANTS becomes its standard name. Missing values stay
    missing. With strict=True, a spelling we do not know raises ValueError, because
    quietly turning it into "missing" would destroy information.
    With strict=False, unknown spellings become missing instead.
    """
    keys = series.str.strip().str.lower()   # "  UK " -> "uk"
    cleaned = keys.map(_COUNTRY_LOOKUP)     # "uk" -> "United Kingdom"; unknown -> missing
    unknown = keys[cleaned.isna() & keys.notna()].unique()
    if strict and len(unknown) > 0:
        _complain_about_unknown(unknown, "country")
    return cleaned


def clean_customer_name(series):
    """Return names with single spaces between words and a capital first letter per word.

    "  mason   WILSON " becomes "Mason Wilson". Missing values stay missing.
    Known limit: title() turns "mcdonald" into "Mcdonald". We accept that, because
    consistent names matter more here than perfect ones.
    """
    # split() cuts a name into words and ignores any amount of spaces around them,
    # join(" ") glues the words back with exactly one space, title() fixes the capitals.
    return series.str.split().str.join(" ").str.title()


# The shape of a basic valid email: something@something.something
#   [^@\s]+   one or more characters that are not "@" and not a space
#   @          one literal @
#   \.        one literal dot
EMAIL_PATTERN = r"[^@\s]+@[^@\s]+\.[^@\s]+"


def clean_email(series):
    """Return emails in lowercase without outer spaces; invalid ones become missing.

    "  Ann.Lee@Example.COM " becomes "ann.lee@example.com".
    "mason.thomas99example.com" (no @) becomes missing, because it cannot be used.
    Values that were already missing stay missing.
    This is a basic shape check. It cannot prove that the mailbox really exists.
    """
    cleaned = series.str.strip().str.lower()
    # fullmatch: the WHOLE text must fit the pattern. na=False treats missing as "no match".
    is_valid = cleaned.str.fullmatch(EMAIL_PATTERN, na=False)
    # where(): keep the value where is_valid is True, otherwise put "missing".
    return cleaned.where(is_valid)


def clean_unit_price(series):
    """Return prices as real numbers. Anything that is not a usable price becomes missing.

    "$24.99" becomes 24.99, and "$1,234.50" becomes 1234.5.
    Zero, negative prices and text that is not a number ("abc") become missing.
    Values that were already missing stay missing.
    """
    # Work on text first: astype(str) makes it safe for both text and number columns.
    text = series.astype(str).str.replace("$", "", regex=False)
    text = text.str.replace(",", "", regex=False).str.strip()
    # to_numeric turns text into numbers. errors="coerce" means: whatever cannot be
    # converted becomes missing instead of crashing.
    numbers = pd.to_numeric(text, errors="coerce")
    # A price must be above zero. where() keeps True values and blanks the rest.
    return numbers.where(numbers > 0)


def _keep_between(series, low, high):
    """Return numbers from low to high (both included); everything else becomes missing."""
    numbers = pd.to_numeric(series, errors="coerce")
    # between() is False for missing values, so they stay missing too.
    return numbers.where(numbers.between(low, high))


def clean_quantity(series):
    """Return quantities that are whole numbers from MIN_QUANTITY to MAX_QUANTITY.

    -5, 0, 9999 and 2.5 become missing. Missing values stay missing.
    """
    numbers = _keep_between(series, MIN_QUANTITY, MAX_QUANTITY)
    # round() rounds each number; a whole number equals its rounded self (3.0 == 3.0).
    return numbers.where(numbers == numbers.round())


def clean_discount(series):
    """Return discounts from MIN_DISCOUNT to MAX_DISCOUNT percent.

    150 becomes missing, because nothing can be more than 100% off. Missing stays missing.
    A missing discount is NOT turned into 0: we do not know that nobody got a discount.
    """
    return _keep_between(series, MIN_DISCOUNT, MAX_DISCOUNT)


def clean_order_date(series):
    """Return real dates. Anything that is not a recognisable date becomes missing (NaT).

    Understands "2024-06-11", "09/06/2024" (day first) and "April 23, 2024".
    "not available", impossible dates such as "31/02/2024" and values that were already
    missing all become NaT, which is the date version of NaN.
    """
    text = series.str.strip()
    result = None
    for date_format in DATE_FORMATS:
        # With an explicit format, a text that does not fit becomes NaT (errors="coerce")
        # instead of being guessed at.
        parsed = pd.to_datetime(text, format=date_format, errors="coerce")
        if result is None:
            result = parsed
        else:
            # Fill only the dates that earlier formats could not read.
            result = result.fillna(parsed)
    return result


def drop_duplicate_rows(df):
    """Return the table without repeated rows. The first copy of each row is kept.

    A row counts as a repeat only if EVERY column is identical (two missing values
    count as identical). Run this AFTER the column cleaners, so rows that differ only
    in spelling or spacing have already become identical.
    """
    # reset_index(drop=True) renumbers the rows 0, 1, 2... so no gaps are left behind.
    return df.drop_duplicates().reset_index(drop=True)


def check_unique_order_ids(df):
    """Raise ValueError if any order_id appears more than once.

    After exact duplicates are removed, a repeated order_id means two DIFFERENT rows claim
    the same order. A program cannot know which one is right, so it stops and reports.
    """
    # keep=False marks EVERY copy of a repeated id, not just the later ones.
    repeated = df.loc[df["order_id"].duplicated(keep=False), "order_id"].unique()
    if len(repeated) > 0:
        shown = ", ".join(sorted(str(value) for value in repeated)[:10])
        raise ValueError(str(len(repeated)) + " order_id values appear more than once: " + shown)


# The columns a table must have before we agree to clean it.
REQUIRED_COLUMNS = [
    "order_id", "order_date", "customer_name", "email", "country",
    "product", "category", "quantity", "unit_price", "discount_percent", "status",
]

# Which recipe cleans which column. A function is a value like any other, so we can
# store it in a dictionary. order_id, product and category are passed through unchanged:
# this data has no problems there.
COLUMN_CLEANERS = {
    "order_date": clean_order_date,
    "customer_name": clean_customer_name,
    "email": clean_email,
    "country": clean_country,
    "quantity": clean_quantity,
    "unit_price": clean_unit_price,
    "discount_percent": clean_discount,
    "status": clean_status,
}


def clean_orders(df):
    """Clean a whole orders table. Return (cleaned_table, report).

    Steps, in this order: check the columns, clean each column, remove repeated rows,
    check that every order_id is unique. The report counts what happened, so nothing
    changes silently. The table you pass in is not modified.
    """
    missing_columns = [name for name in REQUIRED_COLUMNS if name not in df.columns]
    if len(missing_columns) > 0:
        raise ValueError("The table is missing these columns: " + ", ".join(missing_columns))

    cleaned = df.copy()  # work on a copy, so the raw table stays untouched
    values_blanked = {}
    for column, cleaner in COLUMN_CLEANERS.items():
        cleaned[column] = cleaner(df[column])
        # "Blanked" = how many values became missing that were not missing before.
        # int() turns a NumPy number into a plain Python number (we save it as JSON later).
        values_blanked[column] = int(cleaned[column].isna().sum() - df[column].isna().sum())

    # Remove repeated rows only AFTER cleaning, then make sure no order_id repeats.
    cleaned = drop_duplicate_rows(cleaned)
    check_unique_order_ids(cleaned)

    report = {
        "rows_before": len(df),
        "duplicates_removed": len(df) - len(cleaned),
        "rows_after": len(cleaned),
        "values_blanked": values_blanked,
    }
    return cleaned, report
