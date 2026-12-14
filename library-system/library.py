"""The Library class: holds items and members, and applies the lending rules."""

from errors import (
    DuplicateIsbnError,
    DuplicateMemberError,
    ItemNotFoundError,
    MemberNotFoundError,
)
from models import normalize_isbn


class Library:
    """Holds all items and members, and lets us find, lend and take back items."""

    def __init__(self, name):
        self.name = name
        self.items = []    # the shelves (holds Books AND Magazines)
        self.members = []  # the membership register

    def add_item(self, item):
        """Put an item on the shelf. Raise DuplicateIsbnError if the ISBN is taken."""
        # ISBNs must be unique, otherwise find_item could return the wrong item.
        if self.find_item(item.isbn) is not None:
            raise DuplicateIsbnError("An item with ISBN " + item.isbn + " already exists")
        self.items.append(item)

    def add_member(self, member):
        """Register a member. Raise DuplicateMemberError if the name is taken."""
        if self.find_member(member.name) is not None:
            raise DuplicateMemberError(member.name + " is already a member")
        self.members.append(member)

    def find_item(self, isbn):
        """Return the item with this ISBN, or None. Not finding one is a normal outcome."""
        # Same tidy-up the items used, so "978-0-13" finds the item stored as "978013".
        isbn = normalize_isbn(isbn)
        for item in self.items:
            if item.isbn == isbn:
                return item  # early return: stop searching once found
        # Outside the loop on purpose: runs only after EVERY item was checked.
        return None

    def find_member(self, name):
        """Return the member with this name (ignoring capitals and extra spaces), or None."""
        wanted = " ".join(name.split()).lower()
        for member in self.members:
            # lower() makes both sides lowercase, so "ann" matches "Ann".
            if member.name.lower() == wanted:
                return member
        return None

    def lend_item(self, isbn, member_name):
        """Lend the item with this ISBN to a member, and return the item."""
        member = self._get_member(member_name)
        item = self._get_item(isbn)
        member.borrow_item(item)  # the member and item enforce the borrowing rules
        return item

    def receive_return(self, isbn, member_name):
        """Take the item with this ISBN back from a member, and return the item."""
        member = self._get_member(member_name)
        item = self._get_item(isbn)
        member.return_item(item)
        return item

    def catalog(self):
        """Return one text line per item, showing its availability."""
        lines = []
        for item in self.items:
            if item.is_available():
                status = "available"
            else:
                status = "borrowed"
            # Same call on every item, but each class answers in its own way.
            lines.append(item.describe() + " | " + status)
        return lines

    # The two helpers below start with an underscore: they are for use inside
    # this class only. Unlike find_*, they treat "not found" as an error.
    def _get_item(self, isbn):
        item = self.find_item(isbn)
        if item is None:
            raise ItemNotFoundError("No item with ISBN " + isbn)
        return item

    def _get_member(self, name):
        member = self.find_member(name)
        if member is None:
            raise MemberNotFoundError("No member named " + name + " - register them first")
        return member
