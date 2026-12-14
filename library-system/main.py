"""Command-line menu for the library system. Start it with: python main.py

All printing and typing happens in this file. The classes in models.py and
library.py only do the work and raise errors, which keeps them easy to test.
"""

from errors import LibraryError
from library import Library
from models import Book, Magazine, Member


def ask_number(prompt):
    """Keep asking until the person types a whole number, then return it."""
    while True:
        text = input(prompt).strip()
        # isdigit() is True when the text is made of digits, e.g. "42". isascii() rules
        # out look-alike digits such as "²", which pass isdigit() but crash int().
        if text.isascii() and text.isdigit():
            return int(text)  # int() turns the text "42" into the number 42
        print("Please type a number, for example 42.")


def handle_show_catalog(library):
    print("Catalog of", library.name)
    lines = library.catalog()
    if len(lines) == 0:
        print("(no items yet)")
    for line in lines:
        print("-", line)


def handle_add_book(library):
    title = input("Title: ")
    author = input("Author: ")
    isbn = input("ISBN: ")
    book = Book(title, author, isbn)  # may raise ValueError (blank text)
    library.add_item(book)            # may raise DuplicateIsbnError
    print("Added:", book.describe())


def handle_add_magazine(library):
    title = input("Title: ")
    issue = ask_number("Issue number: ")
    isbn = input("ISBN: ")
    magazine = Magazine(title, issue, isbn)
    library.add_item(magazine)
    print("Added:", magazine.describe())


def handle_register_member(library):
    member = Member(input("Member name: "))
    library.add_member(member)
    print("Registered member:", member.name)


def handle_borrow(library):
    name = input("Member name: ").strip()
    isbn = input("ISBN to borrow: ").strip()
    item = library.lend_item(isbn, name)
    # Look the member up again so we print the name as registered ("Ann Lee"),
    # not as typed ("  ann   lee ").
    member = library.find_member(name)
    print(member.name, "borrowed", item.title)


def handle_return(library):
    name = input("Member name: ").strip()
    isbn = input("ISBN to return: ").strip()
    item = library.receive_return(isbn, name)
    member = library.find_member(name)
    print(member.name, "returned", item.title)


def show_menu():
    print()
    print("===== City Library =====")
    print("1. Show catalog")
    print("2. Add a book")
    print("3. Add a magazine")
    print("4. Register a member")
    print("5. Borrow an item")
    print("6. Return an item")
    print("0. Quit")


def main():
    """Run the menu until the person chooses to quit."""
    library = Library("City Library")
    # Ctrl+C (KeyboardInterrupt) or the end of the input (EOFError) would normally
    # crash with a long error report. Catching them lets the program leave politely.
    try:
        while True:  # repeat forever; only "break" gets us out
            show_menu()
            choice = input("Choose an option: ").strip()
            if choice == "0":
                print("Goodbye!")
                break
            # try/except: if anything inside "try" raises one of these errors, Python
            # jumps to "except" instead of crashing, and the menu keeps running.
            try:
                if choice == "1":
                    handle_show_catalog(library)
                elif choice == "2":
                    handle_add_book(library)
                elif choice == "3":
                    handle_add_magazine(library)
                elif choice == "4":
                    handle_register_member(library)
                elif choice == "5":
                    handle_borrow(library)
                elif choice == "6":
                    handle_return(library)
                else:
                    print("Invalid option, please choose a number from the menu.")
            except (LibraryError, ValueError) as error:
                print("Error:", error)
    except (KeyboardInterrupt, EOFError):
        print()
        print("Goodbye!")


# Run main() only when this file is started directly, not when it is imported.
if __name__ == "__main__":
    main()
