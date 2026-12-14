"""Automatic tests for the library system. Run them with: python -m unittest -v

Each test checks ONE behaviour. setUp() runs before every test and builds fresh
objects, so one test can never affect another.
"""

import unittest

from errors import (
    DuplicateIsbnError,
    DuplicateMemberError,
    ItemNotAvailableError,
    ItemNotBorrowedError,
    ItemNotFoundError,
    LibraryError,
    MemberNotFoundError,
)
from library import Library
from models import Book, Item, Magazine, Member


class TestItems(unittest.TestCase):
    def setUp(self):
        self.book = Book("Python Basics", "Sam Lee", "111")
        self.magazine = Magazine("Tech Monthly", 42, "333")

    def test_new_item_is_available(self):
        self.assertTrue(self.book.is_available())

    def test_check_out_makes_item_unavailable(self):
        self.book.check_out()
        self.assertFalse(self.book.is_available())

    def test_check_out_twice_raises_error(self):
        self.book.check_out()
        with self.assertRaises(ItemNotAvailableError):
            self.book.check_out()

    def test_check_in_makes_item_available_again(self):
        self.book.check_out()
        self.book.check_in()
        self.assertTrue(self.book.is_available())

    def test_check_in_when_not_borrowed_raises_error(self):
        with self.assertRaises(ItemNotBorrowedError):
            self.book.check_in()

    def test_describe_is_different_for_each_child(self):
        self.assertEqual(self.book.describe(), "Python Basics by Sam Lee")
        self.assertEqual(self.magazine.describe(), "Tech Monthly (issue 42)")

    def test_children_are_items(self):
        self.assertIsInstance(self.book, Item)
        self.assertIsInstance(self.magazine, Item)

    def test_blank_title_is_rejected(self):
        with self.assertRaises(ValueError):
            Book("   ", "Sam Lee", "111")

    def test_blank_isbn_is_rejected(self):
        with self.assertRaises(ValueError):
            Book("Python Basics", "Sam Lee", "")

    def test_issue_number_must_be_positive(self):
        with self.assertRaises(ValueError):
            Magazine("Tech Monthly", 0, "333")

    def test_outer_spaces_are_removed(self):
        book = Book("  Python Basics  ", "Sam Lee", " 111 ")
        self.assertEqual(book.title, "Python Basics")
        self.assertEqual(book.isbn, "111")

    def test_extra_spaces_inside_text_are_collapsed(self):
        book = Book("  Python    Basics ", "Sam   Lee", "111")
        self.assertEqual(book.title, "Python Basics")
        self.assertEqual(book.author, "Sam Lee")

    def test_title_may_be_only_digits(self):
        # "1984" is a real book title, so digits must be allowed here.
        self.assertEqual(Book("1984", "George Orwell", "444").title, "1984")

    def test_author_made_only_of_digits_is_rejected(self):
        with self.assertRaises(ValueError):
            Book("Python Basics", "42", "111")

    def test_too_long_title_is_rejected(self):
        with self.assertRaises(ValueError):
            Book("x" * 101, "Sam Lee", "111")

    def test_isbn_is_normalized(self):
        book = Book("Python Basics", "Sam Lee", "978-0-13-x")
        self.assertEqual(book.isbn, "978013X")

    def test_isbn_with_letters_is_rejected(self):
        with self.assertRaises(ValueError):
            Book("Python Basics", "Sam Lee", "abc")

    def test_isbn_with_x_in_the_middle_is_rejected(self):
        with self.assertRaises(ValueError):
            Book("Python Basics", "Sam Lee", "12X4")

    def test_isbn_that_is_only_x_is_rejected(self):
        with self.assertRaises(ValueError):
            Book("Python Basics", "Sam Lee", "X")

    def test_isbn_with_look_alike_digit_is_rejected(self):
        with self.assertRaises(ValueError):
            Book("Python Basics", "Sam Lee", "12\u00b2")  # superscript two

    def test_too_long_isbn_is_rejected(self):
        with self.assertRaises(ValueError):
            Book("Python Basics", "Sam Lee", "1" * 14)

    def test_issue_number_must_be_a_whole_number(self):
        with self.assertRaises(ValueError):
            Magazine("Tech Monthly", "42", "333")  # text, not a number


class TestMember(unittest.TestCase):
    def setUp(self):
        self.book = Book("Python Basics", "Sam Lee", "111")
        self.ann = Member("Ann")
        self.ben = Member("Ben")

    def test_borrow_puts_item_on_members_shelf(self):
        self.ann.borrow_item(self.book)
        self.assertIn(self.book, self.ann.borrowed_items)
        self.assertFalse(self.book.is_available())

    def test_borrowing_a_taken_item_fails_and_changes_nothing(self):
        self.ann.borrow_item(self.book)
        with self.assertRaises(ItemNotAvailableError):
            self.ben.borrow_item(self.book)
        # Ben's shelf must still be empty: a failed borrow leaves no trace.
        self.assertEqual(self.ben.borrowed_items, [])

    def test_return_takes_item_off_shelf_and_frees_it(self):
        self.ann.borrow_item(self.book)
        self.ann.return_item(self.book)
        self.assertNotIn(self.book, self.ann.borrowed_items)
        self.assertTrue(self.book.is_available())

    def test_returning_an_item_you_do_not_have_fails(self):
        self.ann.borrow_item(self.book)
        with self.assertRaises(ItemNotBorrowedError):
            self.ben.return_item(self.book)

    def test_blank_name_is_rejected(self):
        with self.assertRaises(ValueError):
            Member("  ")

    def test_name_made_only_of_digits_is_rejected(self):
        with self.assertRaises(ValueError):
            Member("123")

    def test_name_with_a_digit_and_letters_is_allowed(self):
        self.assertEqual(Member("Ann2").name, "Ann2")

    def test_too_long_name_is_rejected(self):
        with self.assertRaises(ValueError):
            Member("A" * 101)


class TestLibrary(unittest.TestCase):
    def setUp(self):
        self.library = Library("City Library")
        self.book = Book("Python Basics", "Sam Lee", "111")
        self.magazine = Magazine("Tech Monthly", 42, "333")
        self.ann = Member("Ann")
        self.library.add_item(self.book)
        self.library.add_item(self.magazine)
        self.library.add_member(self.ann)

    def test_find_item_returns_the_matching_item(self):
        self.assertIs(self.library.find_item("333"), self.magazine)

    def test_find_item_returns_none_when_missing(self):
        self.assertIsNone(self.library.find_item("999"))

    def test_duplicate_isbn_is_rejected(self):
        with self.assertRaises(DuplicateIsbnError):
            self.library.add_item(Book("Other", "Someone", "111"))

    def test_find_member_ignores_capitals(self):
        self.assertIs(self.library.find_member("ANN"), self.ann)

    def test_duplicate_member_is_rejected(self):
        with self.assertRaises(DuplicateMemberError):
            self.library.add_member(Member("ann"))

    def test_lend_item_marks_it_borrowed(self):
        item = self.library.lend_item("111", "Ann")
        self.assertIs(item, self.book)
        self.assertFalse(self.book.is_available())

    def test_lend_unknown_isbn_raises_error(self):
        with self.assertRaises(ItemNotFoundError):
            self.library.lend_item("999", "Ann")

    def test_lend_to_unknown_member_raises_error(self):
        with self.assertRaises(MemberNotFoundError):
            self.library.lend_item("111", "Bob")

    def test_lend_already_borrowed_item_raises_error(self):
        self.library.lend_item("111", "Ann")
        with self.assertRaises(ItemNotAvailableError):
            self.library.lend_item("111", "Ann")

    def test_receive_return_makes_item_available_again(self):
        self.library.lend_item("111", "Ann")
        self.library.receive_return("111", "Ann")
        self.assertTrue(self.book.is_available())

    def test_find_item_ignores_hyphens_and_capitals(self):
        self.library.add_item(Book("Algorithms", "Ada Park", "978013X"))
        self.assertIsNotNone(self.library.find_item("978-0-13-x"))

    def test_same_isbn_written_differently_counts_as_duplicate(self):
        with self.assertRaises(DuplicateIsbnError):
            self.library.add_item(Book("Other", "Someone", "1-1-1"))  # same as "111"

    def test_member_names_match_despite_extra_spaces(self):
        self.library.add_member(Member("Ann Lee"))
        self.assertIsNotNone(self.library.find_member("  ann    lee "))
        with self.assertRaises(DuplicateMemberError):
            self.library.add_member(Member("ANN  LEE"))

    def test_lend_works_with_a_differently_typed_name_and_isbn(self):
        self.library.lend_item(" 1-1-1 ", "  ANN ")
        self.assertFalse(self.book.is_available())

    def test_all_our_errors_share_one_parent(self):
        # This is why main.py can catch LibraryError once for every case.
        with self.assertRaises(LibraryError):
            self.library.lend_item("999", "Ann")

    def test_catalog_lists_every_item_with_status(self):
        self.library.lend_item("333", "Ann")
        self.assertEqual(
            self.library.catalog(),
            [
                "Python Basics by Sam Lee | available",
                "Tech Monthly (issue 42) | borrowed",
            ],
        )


if __name__ == "__main__":
    unittest.main()
