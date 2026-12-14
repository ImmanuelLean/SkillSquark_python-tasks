"""Custom errors for the library system.

Raising a specific error (instead of printing a message) lets the calling code
decide what to do: show the message, retry, or log it.
"""


class LibraryError(Exception):
    """Base class for every error this project raises on purpose.

    Catching LibraryError catches all the specific errors below.
    """


class DuplicateIsbnError(LibraryError):
    """An item with this ISBN is already in the library."""


class DuplicateMemberError(LibraryError):
    """A member with this name is already registered."""


class ItemNotFoundError(LibraryError):
    """No item in the library has this ISBN."""


class MemberNotFoundError(LibraryError):
    """No member in the library has this name."""


class ItemNotAvailableError(LibraryError):
    """The item is already borrowed, so it cannot be borrowed again."""


class ItemNotBorrowedError(LibraryError):
    """The item is not borrowed (or not by this member), so it cannot be returned."""
