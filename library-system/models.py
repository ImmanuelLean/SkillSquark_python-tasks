"""The things a library is made of: items (books, magazines) and members."""

from errors import ItemNotAvailableError, ItemNotBorrowedError

MAX_TEXT_LENGTH = 100  # longest allowed title, author or member name
MAX_ISBN_LENGTH = 13   # ISBNs have 10 or 13 characters (hyphens are not counted)


def _clean_text(value, label):
    """Tidy the text, or raise ValueError if it is empty or too long."""
    # split() breaks the text into words and ignores any amount of spaces/tabs;
    # join() glues them back with single spaces. "  Ann   Lee " becomes "Ann Lee".
    value = " ".join(value.split())
    if value == "":
        raise ValueError(label + " cannot be empty")
    if len(value) > MAX_TEXT_LENGTH:
        raise ValueError(label + " is too long (" + str(MAX_TEXT_LENGTH) + " characters at most)")
    return value


def _require_letter(value, label):
    """Raise ValueError unless the text contains at least one letter."""
    for character in value:
        if character.isalpha():  # True for letters, including non-English ones
            return
    raise ValueError(label + " must contain at least one letter")


def normalize_isbn(text):
    """Remove spaces and hyphens and use capitals: "978-0 13x" becomes "978013X"."""
    return text.replace("-", "").replace(" ", "").upper()


def _check_isbn(isbn):
    """Raise ValueError unless this (already normalized) ISBN is valid."""
    if isbn == "":
        raise ValueError("ISBN cannot be empty")
    if len(isbn) > MAX_ISBN_LENGTH:
        raise ValueError("ISBN can have at most " + str(MAX_ISBN_LENGTH)
                         + " characters (not counting hyphens)")
    # Digits only, except that the very last character may be an X.
    if isbn[-1] == "X":
        body = isbn[:-1]
    else:
        body = isbn
    # isascii() rejects look-alike digits from other scripts, such as "²".
    if body == "" or not (body.isascii() and body.isdigit()):
        raise ValueError("ISBN can contain only digits, hyphens, and a final X")


class Item:
    """Parent class: anything the library can lend. Shared data and behaviour live here."""

    def __init__(self, title, isbn):
        # Digits are fine in a title (for example the book "1984").
        self.title = _clean_text(title, "Title")
        # The ISBN is a unique ID, so two items with the same title can still be told apart.
        # Normalizing first means "978-0-13" and "978013" count as the SAME ISBN.
        isbn = normalize_isbn(isbn)
        _check_isbn(isbn)
        self.isbn = isbn
        # Private by convention (leading underscore): other code must use
        # check_out() and check_in() so the item can protect its own rules.
        # Starts as False because a new item has not been lent out yet.
        self._is_borrowed = False

    def check_out(self):
        """Mark the item as borrowed. Raise ItemNotAvailableError if it already is."""
        if self._is_borrowed:
            raise ItemNotAvailableError(self.title + " is not available")
        self._is_borrowed = True

    def check_in(self):
        """Mark the item as available again. Raise ItemNotBorrowedError if it already is."""
        if not self._is_borrowed:
            raise ItemNotBorrowedError(self.title + " is not currently borrowed")
        self._is_borrowed = False

    def is_available(self):
        """Return True if the item can be borrowed right now."""
        # We store "is borrowed", but callers ask "is available", so flip the value.
        return not self._is_borrowed

    def describe(self):
        """Return a short description. Children override this with more detail."""
        return self.title


class Book(Item):
    """A book: an Item that also has an author."""

    def __init__(self, title, author, isbn):
        # Let the parent set up what every Item has, then add what only a Book has.
        super().__init__(title, isbn)
        author = _clean_text(author, "Author")
        _require_letter(author, "Author")  # "42" is not an author
        self.author = author

    def describe(self):
        """Override: a book is described with its author."""
        return self.title + " by " + self.author


class Magazine(Item):
    """A magazine: an Item that also has an issue number."""

    def __init__(self, title, issue, isbn):
        super().__init__(title, isbn)
        # isinstance() checks the type: reject "42" (text) as well as 0 or negatives.
        if not isinstance(issue, int) or issue < 1:
            raise ValueError("Issue number must be a whole number of 1 or more")
        self.issue = issue

    def describe(self):
        """Override: a magazine is described with its issue number."""
        # str() turns the number into text, because + cannot join text and a number.
        return self.title + " (issue " + str(self.issue) + ")"


class Member:
    """A person who can borrow and return items."""

    def __init__(self, name):
        name = _clean_text(name, "Name")
        _require_letter(name, "Name")  # "123" is not a person's name
        self.name = name
        # Each member gets their own list (their personal shelf of borrowed items).
        self.borrowed_items = []

    def borrow_item(self, item):
        """Borrow an item. Raises ItemNotAvailableError if someone has it."""
        # Do the step that can fail FIRST. If it raises, the next line never runs,
        # so the item's status and the member's shelf can never disagree.
        item.check_out()
        self.borrowed_items.append(item)

    def return_item(self, item):
        """Return an item. Raises ItemNotBorrowedError if this member does not have it."""
        if item not in self.borrowed_items:
            raise ItemNotBorrowedError(self.name + " does not have " + item.title)
        item.check_in()
        self.borrowed_items.remove(item)
