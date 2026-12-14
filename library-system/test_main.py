"""Tests for the command-line menu in main.py.

The menu normally waits for a person to type. In a test we replace input() with a
fake that returns lines from a list, and we capture everything the menu prints.
"""

import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import main


def run_menu(typed_lines):
    """Run main() with fake keyboard input and return everything it printed."""
    output = io.StringIO()  # a fake screen that remembers what was printed
    # side_effect=list: each call to input() returns the next item of the list.
    # side_effect=an error class: every call to input() raises that error.
    with patch("builtins.input", side_effect=typed_lines):
        with redirect_stdout(output):
            main.main()
    return output.getvalue()


class TestMenu(unittest.TestCase):
    def test_quit_says_goodbye(self):
        self.assertIn("Goodbye!", run_menu(["0"]))

    def test_unknown_choice_gives_a_message_and_menu_continues(self):
        output = run_menu(["abc", "9", "0"])
        self.assertEqual(output.count("Invalid option"), 2)
        self.assertIn("Goodbye!", output)

    def test_text_for_issue_number_asks_again(self):
        output = run_menu(["3", "Tech Monthly", "abc", "7", "333", "0"])
        self.assertIn("Please type a number", output)
        self.assertIn("Added: Tech Monthly (issue 7)", output)

    def test_look_alike_digit_for_issue_number_asks_again(self):
        output = run_menu(["3", "Tech Monthly", "\u00b2", "7", "333", "0"])
        self.assertIn("Please type a number", output)
        self.assertIn("Added: Tech Monthly (issue 7)", output)

    def test_digits_only_member_name_shows_an_error(self):
        output = run_menu(["4", "123", "0"])
        self.assertIn("Error: Name must contain at least one letter", output)

    def test_blank_title_shows_an_error_and_menu_continues(self):
        output = run_menu(["2", "   ", "Sam Lee", "111", "0"])
        self.assertIn("Error: Title cannot be empty", output)
        self.assertIn("Goodbye!", output)

    def test_full_borrow_flow(self):
        output = run_menu([
            "2", "Python Basics", "Sam Lee", "111",   # add a book
            "4", "Ann",                               # register a member
            "5", "Ann", "111",                        # borrow it
            "5", "Ann", "111",                        # borrow it again
            "6", "Ann", "111",                        # return it
            "0",
        ])
        self.assertIn("Ann borrowed Python Basics", output)
        self.assertIn("Error: Python Basics is not available", output)
        self.assertIn("Ann returned Python Basics", output)

    def test_messages_show_the_name_as_registered(self):
        output = run_menu([
            "2", "Python Basics", "Sam Lee", "111",
            "4", "Ann Lee",
            "5", "  ann   lee ", "111",   # typed sloppily on purpose
            "0",
        ])
        self.assertIn("Ann Lee borrowed Python Basics", output)

    def test_unknown_member_and_unknown_isbn_show_errors(self):
        output = run_menu(["5", "Bob", "111", "4", "Ann", "5", "Ann", "999", "0"])
        self.assertIn("Error: No member named Bob", output)
        self.assertIn("Error: No item with ISBN 999", output)

    def test_ctrl_c_leaves_politely(self):
        self.assertIn("Goodbye!", run_menu(KeyboardInterrupt))

    def test_end_of_input_leaves_politely(self):
        self.assertIn("Goodbye!", run_menu(EOFError))


class TestAskNumber(unittest.TestCase):
    def test_keeps_asking_until_a_whole_number_is_typed(self):
        with patch("builtins.input", side_effect=["abc", "-5", "4.5", "", "12"]):
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main.ask_number("Number: "), 12)


if __name__ == "__main__":
    unittest.main()
