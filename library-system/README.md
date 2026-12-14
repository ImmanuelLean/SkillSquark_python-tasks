# Library System (Python, command line)

A command-line library manager built with object-oriented Python. You can add books and
magazines, register members, and lend and return items. It was built as **Task 1
(CLI-based Logic & OOP)** of a Python developer internship.

## Features

- Add books and magazines (each with a unique ISBN)
- Register members (names are matched ignoring capital letters)
- Borrow and return items by ISBN
- Show the catalog with each item's availability
- Friendly error messages instead of crashes (unknown ISBN, unknown member,
  item already borrowed, invalid input, and more)
- Leaves politely on Ctrl+C or when the input ends

## Requirements

- Python 3.9 or newer (tested on Python 3.12)
- No third-party packages

## How to run

```
python main.py
```

On Windows you can also use `py main.py`.

## How to run the tests

```
python -m unittest -v
```

All 58 tests should report `ok`. They cover the classes, the lending rules, input
validation, and the menu itself (using a fake keyboard).

## Example session

```
===== City Library =====
1. Show catalog
2. Add a book
3. Add a magazine
4. Register a member
5. Borrow an item
6. Return an item
0. Quit
Choose an option: 2
Title: Python Basics
Author: Sam Lee
ISBN: 111
Added: Python Basics by Sam Lee
Choose an option: 4
Member name: Ann
Registered member: Ann
Choose an option: 5
Member name: Ann
ISBN to borrow: 111
Ann borrowed Python Basics
Choose an option: 5
Member name: Ann
ISBN to borrow: 111
Error: Python Basics is not available
```

## Input rules

| Field | Rule |
|---|---|
| Title | Not blank, up to 100 characters. Digits are allowed (for example "1984") |
| Author, member name | Not blank, up to 100 characters, and must contain at least one letter |
| ISBN | Digits only, optionally ending in `X`; hyphens and spaces are ignored; up to 13 characters. `978-0-13-X` and `978013x` are the same ISBN |
| Issue number | A whole number, 1 or more (the menu asks again if you type anything else) |
| Member names | Matched ignoring capitals and extra spaces: `ann  lee` finds `Ann Lee` |

Extra spaces inside text are collapsed (`"Sam   Lee"` becomes `"Sam Lee"`).

## Project structure

| File | Purpose |
|---|---|
| `models.py` | `Item` (parent), `Book` and `Magazine` (children), and `Member` |
| `library.py` | `Library`: stores items and members and applies the lending rules |
| `errors.py` | Custom error classes, all inheriting from `LibraryError` |
| `main.py` | The command-line menu (all typing and printing happens here) |
| `test_library.py` | Tests for the classes and rules, using Python's built-in `unittest` |
| `test_main.py` | Tests for the menu, with a fake keyboard and a captured screen |

## Design notes

- **Inheritance:** `Book` and `Magazine` inherit shared data and behaviour from `Item`
  and override `describe()` with their own wording.
- **Encapsulation:** an item's borrowed status is private (`_is_borrowed`). It changes
  only through `check_out()` and `check_in()`, which enforce the rules.
- **Separation of concerns:** the classes never print. They return results or raise
  errors, and `main.py` decides what to show. This makes the logic easy to test.
- **Custom errors:** specific error classes (for example `ItemNotAvailableError`) share
  one parent, `LibraryError`, so the menu can catch them all in one place.
- **Consistent state:** the step that can fail runs first when borrowing, so a failed
  borrow never leaves an item and a member's shelf disagreeing.

## Possible next steps

- Save the library to a file or database so data survives after quitting
- Add due dates and late fees
- Add a graphical interface

## Author

Your Name
