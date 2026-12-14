import csv
import json
import tkinter as tk
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from tkinter import messagebox, ttk

try:
    from PIL import Image, ImageTk
except ImportError:  # Pillow is optional; falls back to plain Tk scaling
    Image = ImageTk = None


# ==========================================
# 1. Domain Entities (Encapsulation & Validation)
# ==========================================
class Book:
    def __init__(
        self,
        isbn: str,
        title: str,
        author: str,
        category: str,
        price: float,
        quantity: int,
    ) -> None:
        self._isbn = isbn.strip()
        self.title = title
        self.author = author
        self.category = category
        self.price = price
        self.quantity = quantity

    @property
    def isbn(self) -> str:
        return self._isbn

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str) -> None:
        if not value or not value.strip():
            raise ValueError("Book title cannot be empty.")
        self._title = value.strip()

    @property
    def author(self) -> str:
        return self._author

    @author.setter
    def author(self, value: str) -> None:
        if not value or not value.strip():
            raise ValueError("Author name cannot be empty.")
        self._author = value.strip()

    @property
    def category(self) -> str:
        return self._category

    @category.setter
    def category(self, value: str) -> None:
        if not value or not value.strip():
            raise ValueError("Category cannot be empty.")
        self._category = value.strip()

    @property
    def price(self) -> float:
        return self._price

    @price.setter
    def price(self, value: float) -> None:
        if value < 0:
            raise ValueError("Price cannot be negative.")
        self._price = float(value)

    @property
    def quantity(self) -> int:
        return self._quantity

    @quantity.setter
    def quantity(self, value: int) -> None:
        if value < 0:
            raise ValueError("Stock quantity cannot be negative.")
        self._quantity = int(value)

    def adjust_quantity(self, delta: int) -> None:
        new_qty = self._quantity + delta
        if new_qty < 0:
            raise ValueError(f"Insufficient stock for '{self._title}'. Available: {self._quantity}")
        self._quantity = new_qty

    def to_dict(self) -> dict[str, object]:
        return {
            "isbn": self._isbn,
            "title": self._title,
            "author": self._author,
            "category": self._category,
            "price": self._price,
            "quantity": self._quantity,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "Book":
        return cls(
            isbn=str(data["isbn"]),
            title=str(data["title"]),
            author=str(data["author"]),
            category=str(data["category"]),
            price=float(data["price"]),  # type: ignore[arg-type]
            quantity=int(data["quantity"]),  # type: ignore[arg-type]
        )


class Customer:
    def __init__(self, customer_id: str, name: str, contact: str) -> None:
        if not customer_id.strip() or not name.strip():
            raise ValueError("Customer ID and name are required.")
        self._customer_id = customer_id.strip()
        self._name = name.strip()
        self._contact = contact.strip()
        self._order_ids: list[str] = []

    @property
    def customer_id(self) -> str:
        return self._customer_id

    @property
    def name(self) -> str:
        return self._name

    @property
    def contact(self) -> str:
        return self._contact

    @property
    def order_ids(self) -> list[str]:
        return self._order_ids.copy()

    def record_order(self, order_id: str) -> None:
        if order_id not in self._order_ids:
            self._order_ids.append(order_id)

    def to_dict(self) -> dict[str, object]:
        return {
            "customer_id": self._customer_id,
            "name": self._name,
            "contact": self._contact,
            "order_ids": self._order_ids.copy(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "Customer":
        cust = cls(
            customer_id=str(data["customer_id"]),
            name=str(data["name"]),
            contact=str(data.get("contact", "")),
        )
        raw_orders = data.get("order_ids", [])
        if isinstance(raw_orders, list):
            for oid in raw_orders:
                cust.record_order(str(oid))
        return cust


class OrderItem:
    def __init__(self, book: Book, quantity: int) -> None:
        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero.")
        if book.quantity < quantity:
            raise ValueError(
                f"Insufficient stock for '{book.title}' (Requested: {quantity}, Available: {book.quantity})"
            )
        self._book = book
        self._quantity = quantity
        self._unit_price = book.price

    @property
    def book(self) -> Book:
        return self._book

    @property
    def quantity(self) -> int:
        return self._quantity

    @property
    def unit_price(self) -> float:
        return self._unit_price

    def get_subtotal(self) -> float:
        return round(self._unit_price * self._quantity, 2)

    def to_dict(self) -> dict[str, object]:
        return {
            "isbn": self._book.isbn,
            "title": self._book.title,
            "quantity": self._quantity,
            "unit_price": self._unit_price,
        }


class Order:
    def __init__(
        self,
        order_id: str,
        customer_id: str,
        items: list[OrderItem] | None = None,
        timestamp: str | None = None,
    ) -> None:
        self._order_id = order_id
        self._customer_id = customer_id
        
        self._items: list[OrderItem] = list(items) if items else []
        self._timestamp = timestamp or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    @property
    def order_id(self) -> str:
        return self._order_id

    @property
    def customer_id(self) -> str:
        return self._customer_id

    @property
    def items(self) -> list[OrderItem]:
        return self._items.copy()

    @property
    def timestamp(self) -> str:
        return self._timestamp

    def add_item(self, item: OrderItem) -> None:
        self._items.append(item)

    def calculate_total(self) -> float:
        return round(sum(item.get_subtotal() for item in self._items), 2)

    def generate_receipt(self) -> str:
        lines = [
            f"Order ID: {self._order_id}",
            f"Date: {self._timestamp}",
            f"Customer ID: {self._customer_id}",
            "-" * 38,
        ]
        for item in self._items:
            lines.append(
                f"{item.book.title} x{item.quantity} @ {item.unit_price:.2f} = {item.get_subtotal():.2f}"
            )
        lines.append("-" * 38)
        lines.append(f"Total: ${self.calculate_total():.2f}")
        return "\n".join(lines)

    def to_dict(self) -> dict[str, object]:
        return {
            "order_id": self._order_id,
            "customer_id": self._customer_id,
            "timestamp": self._timestamp,
            "items": [item.to_dict() for item in self._items],
            "total": self.calculate_total(),
        }


# ==========================================
# 2. User Roles (Inheritance & Polymorphism)
# ==========================================
class User(ABC):
    def __init__(self, username: str) -> None:
        self._username = username

    @property
    def username(self) -> str:
        return self._username

    @abstractmethod
    def role_name(self) -> str:
        pass

    @abstractmethod
    def can_manage_catalog(self) -> bool:
        pass

    @abstractmethod
    def can_view_reports(self) -> bool:
        pass

    @abstractmethod
    def can_process_sale(self) -> bool:
        pass


class Admin(User):
    def role_name(self) -> str:
        return "Admin"

    def can_manage_catalog(self) -> bool:
        return True

    def can_view_reports(self) -> bool:
        return True

    def can_process_sale(self) -> bool:
        return True


class Cashier(User):
    def role_name(self) -> str:
        return "Cashier"

    def can_manage_catalog(self) -> bool:
        return False

    def can_view_reports(self) -> bool:
        return False

    def can_process_sale(self) -> bool:
        return True


# ==========================================
# 3. Inventory & Persistence Classes
# ==========================================
class Inventory:
    def __init__(self) -> None:
        self._books: dict[str, Book] = {}

    def add_book(self, book: Book) -> None:
        if book.isbn in self._books:
            raise ValueError(f"Book with ISBN '{book.isbn}' already exists.")
        self._books[book.isbn] = book

    def update_book(
        self,
        isbn: str,
        title: str,
        author: str,
        category: str,
        price: float,
        quantity: int,
    ) -> None:
        book = self.get_book(isbn)
        book.title = title
        book.author = author
        book.category = category
        book.price = price
        book.quantity = quantity

    def delete_book(self, isbn: str) -> None:
        if isbn not in self._books:
            raise KeyError(f"Book with ISBN '{isbn}' not found.")
        del self._books[isbn]

    def get_book(self, isbn: str) -> Book:
        if isbn not in self._books:
            raise KeyError(f"Book with ISBN '{isbn}' not found.")
        return self._books[isbn]

    def list_books(self) -> list[Book]:
        return list(self._books.values())

    def search_books(self, query: str = "", category: str = "All") -> list[Book]:
        q = query.strip().lower()
        results: list[Book] = []
        for book in self._books.values():
            cat_match = (category == "All") or (book.category.lower() == category.lower())
            text_match = (
                not q
                or q in book.title.lower()
                or q in book.author.lower()
                or q in book.isbn.lower()
                or q in book.category.lower()
            )
            if cat_match and text_match:
                results.append(book)
        return results

    def get_low_stock_books(self, threshold: int = 5) -> list[Book]:
        return [b for b in self._books.values() if b.quantity <= threshold]


class StorageManager:
    def __init__(self, file_path: str | None = None) -> None:
        base_dir = Path(__file__).resolve().parent
        self._path = Path(file_path) if file_path else (base_dir / "bookshop_catalog.json")
        if not self._path.is_absolute():
            self._path = base_dir / self._path

    @property
    def file_path(self) -> Path:
        return self._path

    def load(self) -> dict[str, object]:
        if not self._path.exists():
            return {"books": [], "customers": [], "orders": []}
        try:
            with self._path.open("r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                return {"books": [], "customers": [], "orders": []}
            return data
        except (json.JSONDecodeError, OSError):
            return {"books": [], "customers": [], "orders": []}

    def save(
        self,
        books: list[Book],
        customers: list[Customer],
        orders_data: list[dict[str, object]],
    ) -> Path:
        payload = {
            "books": [b.to_dict() for b in books],
            "customers": [c.to_dict() for c in customers],
            "orders": orders_data,
        }
        with self._path.open("w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)
        return self._path

    def export_books_csv(self, books: list[Book], csv_name: str = "books_catalog_2000.csv") -> Path:
        out_path = self._path.parent / csv_name
        with out_path.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["ISBN", "Title", "Author", "Category", "Price", "Quantity"])
            for b in books:
                writer.writerow([b.isbn, b.title, b.author, b.category, f"{b.price:.2f}", b.quantity])
        return out_path


# ==========================================
# 4. Core System Logic (No Tkinter)
# ==========================================
class BookshopSystem:
    def __init__(self, storage: StorageManager | None = None) -> None:
        self._storage = storage or StorageManager()
        self._inventory = Inventory()
        self._customers: dict[str, Customer] = {}
        self._orders_history: list[dict[str, object]] = []
        self._current_user: User = Admin("admin")
        self._load_initial_data()

    @property
    def current_user(self) -> User:
        return self._current_user

    @property
    def data_file_path(self) -> Path:
        return self._storage.file_path

    def switch_role(self, role: str, username: str = "") -> None:
        name = username.strip() or ("admin" if role == "Admin" else "cashier")
        if role == "Admin":
            self._current_user = Admin(name)
        elif role == "Cashier":
            self._current_user = Cashier(name)
        else:
            raise ValueError("Invalid role. Choose Admin or Cashier.")

    def _get_default_books(self) -> list[Book]:
        return [
            # Programming (15)
            Book("978-0132350884", "Clean Code", "Robert C. Martin", "Programming", 45.0, 14),
            Book("978-0137081073", "The Clean Coder", "Robert C. Martin", "Programming", 40.0, 9),
            Book("978-0134494166", "Clean Architecture", "Robert C. Martin", "Programming", 44.0, 11),
            Book("978-0201633610", "Design Patterns", "Erich Gamma", "Programming", 55.0, 4),
            Book("978-0135957059", "The Pragmatic Programmer", "Andrew Hunt", "Programming", 49.0, 12),
            Book("978-0134757599", "Refactoring", "Martin Fowler", "Programming", 52.0, 7),
            Book("978-0321125217", "Domain-Driven Design", "Eric Evans", "Programming", 58.0, 5),
            Book("978-0735619678", "Code Complete", "Steve McConnell", "Programming", 50.0, 8),
            Book("978-1492056355", "Fluent Python", "Luciano Ramalho", "Programming", 60.0, 10),
            Book("978-1593279288", "Python Crash Course", "Eric Matthes", "Programming", 35.0, 18),
            Book("978-1593279929", "Automate the Boring Stuff", "Al Sweigart", "Programming", 32.0, 15),
            Book("978-0134685991", "Effective Java", "Joshua Bloch", "Programming", 48.0, 6),
            Book("978-0596007126", "Head First Design Patterns", "Eric Freeman", "Programming", 46.0, 9),
            Book("978-0131103627", "The C Programming Language", "Brian W. Kernighan", "Programming", 42.0, 3),
            Book("978-0134092669", "Working Effectively with Legacy Code", "Michael Feathers", "Programming", 47.0, 4),

            # Computer Science (10)
            Book("978-0262046305", "Introduction to Algorithms", "Thomas H. Cormen", "Computer Science", 85.0, 6),
            Book("978-1617292231", "Grokking Algorithms", "Aditya Bhargava", "Computer Science", 38.0, 16),
            Book("978-0136042594", "Artificial Intelligence", "Stuart Russell", "Computer Science", 90.0, 5),
            Book("978-1492032649", "Hands-On Machine Learning", "Aurelien Geron", "Computer Science", 65.0, 11),
            Book("978-0262035613", "Deep Learning", "Ian Goodfellow", "Computer Science", 72.0, 4),
            Book("978-1449373320", "Data-Intensive Applications", "Martin Kleppmann", "Computer Science", 56.0, 8),
            Book("978-0133594140", "Computer Networking", "James Kurose", "Computer Science", 78.0, 7),
            Book("978-1119800361", "Operating System Concepts", "Abraham Silberschatz", "Computer Science", 82.0, 5),
            Book("978-0262510875", "Structure & Interpretation of Programs", "Harold Abelson", "Computer Science", 54.0, 3),
            Book("978-1133187790", "Theory of Computation", "Michael Sipser", "Computer Science", 68.0, 0),

            # Literature (10)
            Book("978-0140449136", "Crime and Punishment", "Fyodor Dostoevsky", "Literature", 18.5, 0),
            Book("978-0140449242", "The Brothers Karamazov", "Fyodor Dostoevsky", "Literature", 22.0, 9),
            Book("978-0451524935", "1984", "George Orwell", "Literature", 15.0, 20),
            Book("978-0451526342", "Animal Farm", "George Orwell", "Literature", 12.0, 17),
            Book("978-0061120084", "To Kill a Mockingbird", "Harper Lee", "Literature", 16.5, 13),
            Book("978-0743273565", "The Great Gatsby", "F. Scott Fitzgerald", "Literature", 14.0, 15),
            Book("978-0141439518", "Pride and Prejudice", "Jane Austen", "Literature", 13.5, 11),
            Book("978-0060883287", "One Hundred Years of Solitude", "Gabriel Garcia Marquez", "Literature", 19.0, 8),
            Book("978-0062315007", "The Alchemist", "Paulo Coelho", "Literature", 16.0, 22),
            Book("978-0140449181", "War and Peace", "Leo Tolstoy", "Literature", 25.0, 4),

            # History (8)
            Book("978-0062316097", "Sapiens", "Yuval Noah Harari", "History", 24.0, 14),
            Book("978-0062464316", "Homo Deus", "Yuval Noah Harari", "History", 25.0, 10),
            Book("978-0393317558", "Guns, Germs, and Steel", "Jared Diamond", "History", 21.0, 7),
            Book("978-0140449334", "Meditations", "Marcus Aurelius", "History", 13.0, 19),
            Book("978-0140449150", "The Prince", "Niccolo Machiavelli", "History", 12.5, 12),
            Book("978-1590302255", "The Art of War", "Sun Tzu", "History", 11.0, 16),
            Book("978-0375725609", "The Rise & Fall of Third Reich", "William L. Shirer", "History", 30.0, 3),
            Book("978-0812968255", "The Silk Roads", "Peter Frankopan", "History", 23.0, 6),

            # Science & Self-Development (7)
            Book("978-0553380163", "A Brief History of Time", "Stephen Hawking", "Science", 18.0, 13),
            Book("978-0345539434", "Cosmos", "Carl Sagan", "Science", 20.0, 9),
            Book("978-0198788607", "The Selfish Gene", "Richard Dawkins", "Science", 19.5, 6),
            Book("978-0374533557", "Thinking, Fast and Slow", "Daniel Kahneman", "Science", 22.0, 11),
            Book("978-0735211292", "Atomic Habits", "James Clear", "Self-Development", 21.0, 25),
            Book("978-1455586691", "Deep Work", "Cal Newport", "Self-Development", 20.0, 14),
            Book("978-0671027032", "How to Win Friends & Influence", "Dale Carnegie", "Self-Development", 17.0, 2),
        ]

    def _load_initial_data(self) -> None:
        raw = self._storage.load()
        books_raw = raw.get("books", [])
        customers_raw = raw.get("customers", [])
        orders_raw = raw.get("orders", [])

        if isinstance(books_raw, list) and books_raw:
            for item in books_raw:
                if isinstance(item, dict):
                    try:
                        self._inventory.add_book(Book.from_dict(item))
                    except (ValueError, KeyError, TypeError):
                        continue
        else:
            for b in self._get_default_books():
                self._inventory.add_book(b)

        # Import additional books from the external CSV catalog.
        # Existing ISBNs are preserved to keep saved stock and edits.
        catalog_csv = self._storage.file_path.parent / "books_catalog_2000.csv"
        if catalog_csv.exists():
            try:
                known_isbns = {b.isbn for b in self._inventory.list_books()}
                with catalog_csv.open("r", newline="", encoding="utf-8-sig") as f:
                    for row in csv.DictReader(f):
                        isbn = (row.get("ISBN") or "").strip()
                        if not isbn or isbn in known_isbns:
                            continue
                        try:
                            book = Book(
                                isbn=isbn,
                                title=row["Title"],
                                author=row["Author"],
                                category=row["Category"],
                                price=float(row["Price"]),
                                quantity=int(row["Quantity"]),
                            )
                            self._inventory.add_book(book)
                            known_isbns.add(isbn)
                        except (ValueError, KeyError, TypeError):
                            continue
            except OSError:
                pass

        if isinstance(customers_raw, list) and customers_raw:
            for item in customers_raw:
                if isinstance(item, dict):
                    c = Customer.from_dict(item)
                    self._customers[c.customer_id] = c
        else:
            c1 = Customer("C001", "Walk-in Customer", "N/A")
            c2 = Customer("C002", "Sara Ahmed", "sara@example.com")
            c3 = Customer("C003", "Omar Hassan", "omar@example.com")
            self._customers[c1.customer_id] = c1
            self._customers[c2.customer_id] = c2
            self._customers[c3.customer_id] = c3

        if isinstance(orders_raw, list):
            self._orders_history = [o for o in orders_raw if isinstance(o, dict)]

        self._persist()

    def _persist(self) -> Path:
        return self._storage.save(
            books=self._inventory.list_books(),
            customers=list(self._customers.values()),
            orders_data=self._orders_history,
        )

    def save_files_to_device(self) -> tuple[Path, Path]:
        json_path = self._persist()
        csv_path = self._storage.export_books_csv(self._inventory.list_books(), "books_catalog_2000.csv")
        return json_path, csv_path

    def add_book(
        self, isbn: str, title: str, author: str, category: str, price: float, quantity: int
    ) -> None:
        if not self._current_user.can_manage_catalog():
            raise PermissionError("Only Admin can add books to the catalog.")
        book = Book(isbn, title, author, category, price, quantity)
        self._inventory.add_book(book)
        self._persist()

    def edit_book(
        self, isbn: str, title: str, author: str, category: str, price: float, quantity: int
    ) -> None:
        if not self._current_user.can_manage_catalog():
            raise PermissionError("Only Admin can edit books.")
        self._inventory.update_book(isbn, title, author, category, price, quantity)
        self._persist()

    def remove_book(self, isbn: str) -> None:
        if not self._current_user.can_manage_catalog():
            raise PermissionError("Only Admin can delete books.")
        self._inventory.delete_book(isbn)
        self._persist()

    def search_books(self, query: str = "", category: str = "All") -> list[Book]:
        return self._inventory.search_books(query=query, category=category)

    def get_categories(self) -> list[str]:
        cats = sorted({b.category for b in self._inventory.list_books()})
        return ["All"] + cats

    def register_customer(self, customer_id: str, name: str, contact: str) -> Customer:
        cid = customer_id.strip()
        if cid in self._customers:
            raise ValueError(f"Customer ID '{cid}' already exists.")
        customer = Customer(cid, name, contact)
        self._customers[cid] = customer
        self._persist()
        return customer

    def list_customers(self) -> list[Customer]:
        return list(self._customers.values())

    def checkout(self, customer_id: str, cart_items: list[tuple[str, int]]) -> Order:
        if not self._current_user.can_process_sale():
            raise PermissionError("Current user is not permitted to process sales.")
        if customer_id not in self._customers:
            raise KeyError(f"Customer '{customer_id}' not found.")
        if not cart_items:
            raise ValueError("Cart is empty. Add at least one book before checkout.")

        order_id = f"ORD-{len(self._orders_history) + 1:04d}"
        order = Order(order_id=order_id, customer_id=customer_id)

        prepared_items: list[OrderItem] = []
        for isbn, qty in cart_items:
            book = self._inventory.get_book(isbn)
            prepared_items.append(OrderItem(book=book, quantity=qty))

        for item in prepared_items:
            item.book.adjust_quantity(-item.quantity)
            order.add_item(item)

        customer = self._customers[customer_id]
        customer.record_order(order_id)
        self._orders_history.append(order.to_dict())
        self._persist()
        return order

    def get_low_stock_alerts(self, threshold: int = 5) -> list[Book]:
        return self._inventory.get_low_stock_books(threshold=threshold)

    def get_sales_report(self) -> dict[str, object]:
        if not self._current_user.can_view_reports():
            raise PermissionError("Sales reports are restricted to Admin.")

        total_revenue = 0.0
        sold_by_book: dict[str, dict[str, object]] = {}

        for order in self._orders_history:
            total_revenue += float(order.get("total", 0.0))  # type: ignore[arg-type]
            items = order.get("items", [])
            if isinstance(items, list):
                for it in items:
                    if isinstance(it, dict):
                        title = str(it.get("title", "Unknown"))
                        qty = int(it.get("quantity", 0))  # type: ignore[arg-type]
                        if title not in sold_by_book:
                            sold_by_book[title] = {"title": title, "units_sold": 0}
                        sold_by_book[title]["units_sold"] = int(sold_by_book[title]["units_sold"]) + qty  # type: ignore[arg-type]

        best_sellers = sorted(
            sold_by_book.values(),
            key=lambda x: int(x["units_sold"]),  # type: ignore[arg-type]
            reverse=True,
        )

        return {
            "total_orders": len(self._orders_history),
            "total_revenue": round(total_revenue, 2),
            "best_sellers": best_sellers,
        }


# ==========================================
# 5. Storefront-Styled Tkinter GUI Class
# ==========================================
# ---- BookNest colour palette (taken from the logo) ----
GREEN = "#1f4a33"       # deep forest green (logo banner)
GREEN_MID = "#2f6b4a"
GOLD = "#e8b04a"        # logo gold
GOLD_DARK = "#b9781f"
BURGUNDY = "#7a2232"    # burgundy book in the logo
CREAM = "#fbf3df"       # main background
PANEL = "#f6ebd0"       # secondary panels / tabs
SAND = "#f0dfb5"        # banner, book covers
CARD = "#fffaf0"        # cards, inputs, tables
INK = "#2b2118"         # main text
MUTED = "#6b5b45"       # secondary text
LIGHT_TEXT = "#fffaf0"  # text on dark buttons


class BookshopGUI:
    CARDS_PER_PAGE = 4

    def __init__(self, root: tk.Tk, system: BookshopSystem) -> None:
        self.root = root
        self.system = system
        self.cart: list[tuple[str, int]] = []
        self.page_index = 0

        self.root.title("BookNest - Bookshop Management System")
        self.root.geometry("1120x760")
        logo_path = Path(__file__).resolve().parent / "booknest_logo.png"
        self.logo_image = None   # small version for the header
        self._icon_image = None  # small version for the window icon
        if logo_path.exists():
            self.logo_image, self._icon_image = self._load_logo(logo_path)
            if self._icon_image is not None:
                try:
                    self.root.iconphoto(True, self._icon_image)
                except tk.TclError:
                    pass
        self.root.minsize(980, 680)
        self.root.configure(bg=CREAM)

        self._configure_styles()
        self._build_top_bar()
        self._build_notebook()
        self._refresh_all()

    def _configure_styles(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TNotebook", background=CREAM, borderwidth=0)
        style.configure(
            "TNotebook.Tab",
            font=("Arial", 10, "bold"),
            padding=(14, 7),
            background=SAND,
            foreground=GREEN,
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", GREEN), ("active", GOLD)],
            foreground=[("selected", LIGHT_TEXT), ("active", INK)],
        )
        style.configure(
            "Treeview",
            font=("Arial", 10),
            rowheight=25,
            background=CARD,
            fieldbackground=CARD,
            foreground=INK,
        )
        style.map(
            "Treeview",
            background=[("selected", GOLD)],
            foreground=[("selected", INK)],
        )
        style.configure(
            "Treeview.Heading",
            font=("Arial", 10, "bold"),
            background=GREEN,
            foreground=LIGHT_TEXT,
            relief="flat",
        )
        style.map("Treeview.Heading", background=[("active", GREEN_MID)])
        style.configure("TCombobox", fieldbackground=CARD, background=SAND, foreground=INK)

    def _load_logo(self, path: Path):
        """Return (header_logo, icon_logo) already scaled down, or (None, None)."""
        try:
            if Image is not None:
                # High-quality resize that keeps the aspect ratio.
                img = Image.open(path).convert("RGBA")
                header = img.copy()
                header.thumbnail((80, 64), Image.LANCZOS)
                icon = img.copy()
                icon.thumbnail((64, 64), Image.LANCZOS)
                return ImageTk.PhotoImage(header), ImageTk.PhotoImage(icon)

            # Fallback without Pillow: same factor on both axes (keeps proportions).
            full = tk.PhotoImage(file=str(path))
            factor = max(1, -(-max(full.width(), full.height()) // 64))  # ceil division
            small = full.subsample(factor, factor)
            return small, small
        except (tk.TclError, OSError) as exc:
            print("Logo could not be loaded:", exc)
            return None, None

    def _build_top_bar(self) -> None:
        header = tk.Frame(self.root, bg=GREEN, padx=18, pady=10)
        header.pack(fill=tk.X)

        # Search bar on left/center like reference image
        search_wrap = tk.Frame(header, bg=GREEN)
        search_wrap.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 20))

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._on_filter_changed())
        tk.Entry(
            search_wrap,
            textvariable=self.search_var,
            font=("Arial", 10),
            relief=tk.FLAT,
            bd=0,
            bg=CARD,
            fg=INK,
            insertbackground=INK,
            width=45,
        ).pack(side=tk.LEFT, ipady=4)

        tk.Button(
            search_wrap,
            text="بحث",
            bg=GOLD,
            fg=INK,
            activebackground=GOLD_DARK,
            relief=tk.FLAT,
            font=("Arial", 10, "bold"),
            padx=12,
            pady=3,
            cursor="hand2",
            command=self._on_filter_changed,
        ).pack(side=tk.LEFT, padx=(4, 10))

        self.cat_var = tk.StringVar(value="All")
        self.cat_combo = ttk.Combobox(search_wrap, textvariable=self.cat_var, state="readonly", width=18)
        self.cat_combo.pack(side=tk.LEFT)
        self.cat_combo.bind("<<ComboboxSelected>>", lambda *_: self._on_filter_changed())

        # Brand + actions on right
        brand_box = tk.Frame(header, bg=GREEN)
        brand_box.pack(side=tk.RIGHT)

        tk.Button(
            brand_box,
            text="Save to Device",
            bg=CARD,
            fg=GREEN,
            activebackground=SAND,
            relief=tk.FLAT,
            font=("Arial", 9, "bold"),
            padx=10,
            pady=4,
            cursor="hand2",
            command=self._on_save_to_device,
        ).pack(side=tk.LEFT, padx=(0, 8))

        self.role_var = tk.StringVar(value=self.system.current_user.role_name())
        role_menu = tk.OptionMenu(
            brand_box, self.role_var, "Admin", "Cashier", command=lambda r: self._on_role_change(r)
        )
        role_menu.config(font=("Arial", 9, "bold"), bg=CARD, fg=INK, activebackground=SAND, relief=tk.FLAT, highlightthickness=0)
        role_menu.pack(side=tk.LEFT, padx=(0, 12))

        if self.logo_image is not None:
            tk.Label(brand_box, image=self.logo_image, bg=GREEN).pack(side=tk.RIGHT, padx=(8, 4))
        tk.Label(
            brand_box,
            text="BookNest",
            font=("Arial", 16, "bold"),
            bg=GREEN,
            fg=GOLD,
        ).pack(side=tk.RIGHT)

    def _build_notebook(self) -> None:
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=14, pady=(0, 12))

        self.tab_store = tk.Frame(self.notebook, bg=CREAM)
        self.tab_sales = tk.Frame(self.notebook, bg=PANEL, padx=12, pady=12)
        self.tab_customers = tk.Frame(self.notebook, bg=PANEL, padx=12, pady=12)
        self.tab_reports = tk.Frame(self.notebook, bg=PANEL, padx=12, pady=12)

        self.notebook.add(self.tab_store, text="كل الكتب (2000 كتاب)")
        self.notebook.add(self.tab_sales, text="المبيعات والإيصال")
        self.notebook.add(self.tab_customers, text="العملاء")
        self.notebook.add(self.tab_reports, text="التقارير والتنبيهات")

        self._build_store_tab()
        self._build_sales_tab()
        self._build_customers_tab()
        self._build_reports_tab()

    def _build_store_tab(self) -> None:
        # Soft pink promo banner inspired by reference image
        banner = tk.Frame(self.tab_store, bg=SAND, padx=28, pady=18)
        banner.pack(fill=tk.X, padx=10, pady=(6, 12))

        banner_right = tk.Frame(banner, bg=SAND)
        banner_right.pack(side=tk.RIGHT)

        tk.Label(
            banner_right,
            text="أكثر الكتب تحميلاً لهذا الشهر",
            font=("Arial", 16, "bold"),
            bg=SAND,
            fg=INK,
        ).pack(anchor="e")

        tk.Label(
            banner_right,
            text="كتالوج يضم 2000 سجل متنوعًا عبر 29 تصنيفًا، مع إمكانية البحث والتصفية.",
            font=("Arial", 10),
            bg=SAND,
            fg=MUTED,
        ).pack(anchor="e", pady=(4, 10))

        tk.Button(
            banner_right,
            text="تصفح الكل",
            bg=BURGUNDY,
            fg=LIGHT_TEXT,
            relief=tk.FLAT,
            font=("Arial", 9, "bold"),
            padx=14,
            pady=4,
            cursor="hand2",
            command=self._reset_filters,
        ).pack(anchor="e")

        self.catalog_counter_var = tk.StringVar(value="إجمالي الكتب: 2000")
        tk.Label(
            banner,
            textvariable=self.catalog_counter_var,
            font=("Arial", 11, "bold"),
            bg=CREAM,
            fg=BURGUNDY,
            padx=12,
            pady=6,
        ).pack(side=tk.LEFT)

        # Section header + pagination controls
        sec_bar = tk.Frame(self.tab_store, bg=CREAM, padx=12)
        sec_bar.pack(fill=tk.X)

        tk.Label(
            sec_bar,
            text="الكتب الأكثر رواجاً",
            font=("Arial", 13, "bold"),
            bg=CREAM,
            fg=INK,
        ).pack(side=tk.RIGHT)

        nav_box = tk.Frame(sec_bar, bg=CREAM)
        nav_box.pack(side=tk.LEFT)

        tk.Button(nav_box, text="< السابق", command=self._prev_page, padx=8, pady=2).pack(side=tk.LEFT, padx=3)
        self.page_info_var = tk.StringVar(value="صفحة 1")
        tk.Label(nav_box, textvariable=self.page_info_var, font=("Arial", 9, "bold"), bg=CREAM).pack(
            side=tk.LEFT, padx=6
        )
        tk.Button(nav_box, text="التالي >", command=self._next_page, padx=8, pady=2).pack(side=tk.LEFT, padx=3)

        # 4 Red-Bordered Book Cards Row (like reference image)
        self.cards_container = tk.Frame(self.tab_store, bg=CREAM, padx=12, pady=10)
        self.cards_container.pack(fill=tk.X)

        # Admin book management + full catalog table below
        admin_bar = tk.LabelFrame(self.tab_store, text="إدارة الكتب (Admin) والجدول الكامل", bg=PANEL, padx=8, pady=6)
        admin_bar.pack(fill=tk.BOTH, expand=True, padx=12, pady=(4, 6))

        form_row = tk.Frame(admin_bar, bg=PANEL)
        form_row.pack(fill=tk.X, pady=(0, 6))

        self.entries: dict[str, tk.Entry] = {}
        for lbl, key, w in [
            ("ISBN", "isbn", 13),
            ("Title", "title", 18),
            ("Author", "author", 14),
            ("Category", "category", 12),
            ("Price", "price", 7),
            ("Qty", "qty", 6),
        ]:
            tk.Label(form_row, text=f"{lbl}:", bg=PANEL, font=("Arial", 8, "bold")).pack(side=tk.LEFT, padx=(4, 1))
            ent = tk.Entry(form_row, width=w, font=("Arial", 9))
            ent.pack(side=tk.LEFT, padx=(0, 4))
            self.entries[key] = ent

        self.btn_add_book = tk.Button(form_row, text="Add", bg="#3f7d3a", fg=LIGHT_TEXT, relief=tk.FLAT, command=self._on_add_book)
        self.btn_add_book.pack(side=tk.LEFT, padx=2)
        self.btn_edit_book = tk.Button(form_row, text="Update", bg=GOLD_DARK, fg=LIGHT_TEXT, relief=tk.FLAT, command=self._on_edit_book)
        self.btn_edit_book.pack(side=tk.LEFT, padx=2)
        self.btn_del_book = tk.Button(form_row, text="Delete", bg="#8b1e2d", fg=LIGHT_TEXT, relief=tk.FLAT, command=self._on_delete_book)
        self.btn_del_book.pack(side=tk.LEFT, padx=2)

        cols = ("isbn", "title", "author", "category", "price", "qty")
        self.books_tree = ttk.Treeview(admin_bar, columns=cols, show="headings", height=6)
        for col, text, w in [
            ("isbn", "ISBN", 125),
            ("title", "Title", 250),
            ("author", "Author", 170),
            ("category", "Category", 120),
            ("price", "Price ($)", 80),
            ("qty", "Stock", 70),
        ]:
            self.books_tree.heading(col, text=text)
            self.books_tree.column(col, width=w, anchor="center" if col in ("price", "qty") else "w")
        self.books_tree.pack(fill=tk.BOTH, expand=True)
        self.books_tree.bind("<<TreeviewSelect>>", self._on_book_selected)

    def _render_book_cards(self, books: list[Book]) -> None:
        for child in self.cards_container.winfo_children():
            child.destroy()

        total_pages = max(1, (len(books) + self.CARDS_PER_PAGE - 1) // self.CARDS_PER_PAGE)
        if self.page_index >= total_pages:
            self.page_index = total_pages - 1
        self.page_index = max(self.page_index, 0)

        start = self.page_index * self.CARDS_PER_PAGE
        page_books = books[start : start + self.CARDS_PER_PAGE]
        self.page_info_var.set(f"صفحة {self.page_index + 1} من {total_pages} ({len(books)} كتاب)")

        for idx, book in enumerate(page_books):
            # Red outer border card matching reference design
            outer = tk.Frame(self.cards_container, bg=GOLD_DARK, padx=2, pady=2)
            outer.grid(row=0, column=idx, padx=7, sticky="nsew")
            self.cards_container.columnconfigure(idx, weight=1)

            inner = tk.Frame(outer, bg=CARD, padx=10, pady=10)
            inner.pack(fill=tk.BOTH, expand=True)

            tk.Label(inner, text=book.category, font=("Arial", 8), bg=CARD, fg="#8a7a5c").pack(anchor="e")
            tk.Label(
                inner,
                text=book.title,
                font=("Arial", 10, "bold"),
                bg=CREAM,
                fg=INK,
                wraplength=190,
                justify=tk.RIGHT,
            ).pack(anchor="e", pady=(2, 2))
            tk.Label(
                inner,
                text=f"${book.price:.2f}  |  Stock: {book.quantity}",
                font=("Arial", 9, "bold"),
                bg=CREAM,
                fg=BURGUNDY,
            ).pack(anchor="e", pady=(0, 8))

            # Cover thumbnail box
            cover = tk.Frame(inner, bg=SAND, relief=tk.SOLID, bd=1, padx=8, pady=12)
            cover.pack(fill=tk.X, pady=(0, 8))
            tk.Label(
                cover,
                text=book.title,
                font=("Arial", 10, "bold"),
                bg=SAND,
                fg=INK,
                wraplength=170,
            ).pack()
            tk.Label(
                cover,
                text=book.author,
                font=("Arial", 8),
                bg=SAND,
                fg=MUTED,
            ).pack(pady=(4, 0))

            tk.Button(
                inner,
                text="إضافة للسلة",
                bg=GREEN,
                fg=LIGHT_TEXT,
                relief=tk.FLAT,
                font=("Arial", 8, "bold"),
                pady=3,
                cursor="hand2",
                command=lambda b_isbn=book.isbn: self._quick_add_to_cart(b_isbn),
            ).pack(fill=tk.X)

    # --- Sales Tab ---
    def _build_sales_tab(self) -> None:
        top = tk.Frame(self.tab_sales, bg=CREAM, padx=10, pady=8)
        top.pack(fill=tk.X, pady=(0, 8))

        tk.Label(top, text="Customer:", bg=CREAM, font=("Arial", 9, "bold")).pack(side=tk.LEFT)
        self.sale_cust_var = tk.StringVar()
        self.sale_cust_combo = ttk.Combobox(top, textvariable=self.sale_cust_var, state="readonly", width=24)
        self.sale_cust_combo.pack(side=tk.LEFT, padx=6)

        tk.Label(top, text="Book:", bg=CREAM, font=("Arial", 9, "bold")).pack(side=tk.LEFT)
        self.sale_book_var = tk.StringVar()
        self.sale_book_combo = ttk.Combobox(top, textvariable=self.sale_book_var, state="readonly", width=38)
        self.sale_book_combo.pack(side=tk.LEFT, padx=6)

        tk.Label(top, text="Qty:", bg=CREAM, font=("Arial", 9, "bold")).pack(side=tk.LEFT)
        self.sale_qty_var = tk.StringVar(value="1")
        tk.Entry(top, textvariable=self.sale_qty_var, width=5).pack(side=tk.LEFT, padx=4)

        tk.Button(top, text="Add to Cart", bg=GREEN_MID, fg=LIGHT_TEXT, relief=tk.FLAT, command=self._on_add_to_cart).pack(
            side=tk.LEFT, padx=6
        )

        mid = tk.Frame(self.tab_sales, bg=PANEL)
        mid.pack(fill=tk.BOTH, expand=True)

        cart_box = tk.LabelFrame(mid, text="Shopping Cart", bg=CREAM, padx=8, pady=8)
        cart_box.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 6))
        self.cart_list = tk.Listbox(cart_box, font=("Arial", 10))
        self.cart_list.pack(fill=tk.BOTH, expand=True)

        self.cart_total_var = tk.StringVar(value="Total: $0.00")
        tk.Label(cart_box, textvariable=self.cart_total_var, font=("Arial", 11, "bold"), bg=CREAM).pack(
            anchor="e", pady=4
        )

        btns = tk.Frame(cart_box, bg=CREAM)
        btns.pack(fill=tk.X)
        tk.Button(btns, text="Clear Cart", command=self._on_clear_cart).pack(side=tk.LEFT)
        tk.Button(btns, text="Complete Sale", bg=GREEN_MID, fg=LIGHT_TEXT, relief=tk.FLAT, command=self._on_checkout).pack(
            side=tk.RIGHT
        )

        rec_box = tk.LabelFrame(mid, text="Receipt", bg=CREAM, padx=8, pady=8)
        rec_box.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(6, 0))
        self.receipt_text = tk.Text(rec_box, font=("Consolas", 10), state=tk.DISABLED, bg=PANEL)
        self.receipt_text.pack(fill=tk.BOTH, expand=True)

    # --- Customers Tab ---
    def _build_customers_tab(self) -> None:
        form = tk.LabelFrame(self.tab_customers, text="Register Customer", bg=CREAM, padx=8, pady=8)
        form.pack(fill=tk.X, pady=(0, 8))

        self.cust_id_var = tk.StringVar()
        self.cust_name_var = tk.StringVar()
        self.cust_contact_var = tk.StringVar()

        tk.Label(form, text="ID:", bg=CREAM).pack(side=tk.LEFT)
        tk.Entry(form, textvariable=self.cust_id_var, width=12).pack(side=tk.LEFT, padx=4)
        tk.Label(form, text="Name:", bg=CREAM).pack(side=tk.LEFT)
        tk.Entry(form, textvariable=self.cust_name_var, width=22).pack(side=tk.LEFT, padx=4)
        tk.Label(form, text="Contact:", bg=CREAM).pack(side=tk.LEFT)
        tk.Entry(form, textvariable=self.cust_contact_var, width=22).pack(side=tk.LEFT, padx=4)
        tk.Button(form, text="Register", bg=GREEN_MID, fg=LIGHT_TEXT, relief=tk.FLAT, command=self._on_register_customer).pack(
            side=tk.LEFT, padx=6
        )

        self.cust_tree = ttk.Treeview(self.tab_customers, columns=("id", "name", "contact", "orders"), show="headings")
        for col, text, w in [("id", "ID", 120), ("name", "Name", 240), ("contact", "Contact", 240), ("orders", "Orders", 120)]:
            self.cust_tree.heading(col, text=text)
            self.cust_tree.column(col, width=w, anchor="center" if col in ("id", "orders") else "w")
        self.cust_tree.pack(fill=tk.BOTH, expand=True)

    # --- Reports Tab ---
    def _build_reports_tab(self) -> None:
        self.report_summary_var = tk.StringVar(value="")
        tk.Label(self.tab_reports, textvariable=self.report_summary_var, font=("Arial", 11, "bold"), bg=PANEL).pack(
            anchor="w", pady=(0, 8)
        )

        split = tk.Frame(self.tab_reports, bg=PANEL)
        split.pack(fill=tk.BOTH, expand=True)

        alerts_box = tk.LabelFrame(split, text="Low / Out-of-Stock Alerts (<= 5)", bg=CREAM, padx=8, pady=8)
        alerts_box.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 6))
        self.alerts_list = tk.Listbox(alerts_box, font=("Arial", 10))
        self.alerts_list.pack(fill=tk.BOTH, expand=True)

        best_box = tk.LabelFrame(split, text="Best-Selling Books", bg=CREAM, padx=8, pady=8)
        best_box.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(6, 0))
        self.bestsellers_list = tk.Listbox(best_box, font=("Arial", 10))
        self.bestsellers_list.pack(fill=tk.BOTH, expand=True)

    # --- Actions & Refresh ---
    def _on_filter_changed(self) -> None:
        self.page_index = 0
        self._refresh_books_view()

    def _reset_filters(self) -> None:
        self.search_var.set("")
        self.cat_var.set("All")
        self.page_index = 0
        self._refresh_books_view()

    def _prev_page(self) -> None:
        if self.page_index > 0:
            self.page_index -= 1
            self._refresh_books_view()

    def _next_page(self) -> None:
        books = self.system.search_books(query=self.search_var.get(), category=self.cat_var.get())
        total_pages = max(1, (len(books) + self.CARDS_PER_PAGE - 1) // self.CARDS_PER_PAGE)
        if self.page_index < total_pages - 1:
            self.page_index += 1
            self._refresh_books_view()

    def _on_save_to_device(self) -> None:
        json_path, csv_path = self.system.save_files_to_device()
        messagebox.showinfo("Saved", f"Saved to device:\nJSON: {json_path}\nCSV: {csv_path}")

    def _on_role_change(self, role: str) -> None:
        self.system.switch_role(role)
        can_manage = self.system.current_user.can_manage_catalog()
        st = tk.NORMAL if can_manage else tk.DISABLED
        self.btn_add_book.config(state=st)
        self.btn_edit_book.config(state=st)
        self.btn_del_book.config(state=st)
        self._refresh_reports()

    def _on_book_selected(self, _event: object) -> None:
        sel = self.books_tree.selection()
        if not sel:
            return
        vals = self.books_tree.item(sel[0], "values")
        if len(vals) >= 6:
            keys = ["isbn", "title", "author", "category", "price", "qty"]
            for k, v in zip(keys, vals):
                self.entries[k].delete(0, tk.END)
                self.entries[k].insert(0, v)

    def _read_form(self) -> tuple[str, str, str, str, float, int]:
        return (
            self.entries["isbn"].get().strip(),
            self.entries["title"].get().strip(),
            self.entries["author"].get().strip(),
            self.entries["category"].get().strip(),
            float(self.entries["price"].get().strip()),
            int(self.entries["qty"].get().strip()),
        )

    def _on_add_book(self) -> None:
        try:
            self.system.add_book(*self._read_form())
            self._refresh_all()
            messagebox.showinfo("Success", "Book added.")
        except (ValueError, KeyError) as e:
            messagebox.showerror("Error", str(e))

    def _on_edit_book(self) -> None:
        try:
            self.system.edit_book(*self._read_form())
            self._refresh_all()
            messagebox.showinfo("Success", "Book updated.")
        except (ValueError, KeyError) as e:
            messagebox.showerror("Error", str(e))

    def _on_delete_book(self) -> None:
        try:
            isbn = self.entries["isbn"].get().strip()
            self.system.remove_book(isbn)
            self._refresh_all()
            messagebox.showinfo("Success", "Book deleted.")
        except (ValueError, KeyError) as e:
            messagebox.showerror("Error", str(e))

    def _quick_add_to_cart(self, isbn: str) -> None:
        try:
            book = next((b for b in self.system.search_books(query=isbn) if b.isbn == isbn), None)
            if book is None or book.quantity <= 0:
                raise ValueError("Book is out of stock.")
            already = sum(q for i, q in self.cart if i == isbn)
            if already + 1 > book.quantity:
                raise ValueError("No more stock available for this book.")
            self.cart.append((isbn, 1))
            self._refresh_cart()
            messagebox.showinfo("Cart", f"Added '{book.title}' to cart.")
        except (ValueError, KeyError) as e:
            messagebox.showerror("Cart Error", str(e))

    def _on_add_to_cart(self) -> None:
        try:
            label = self.sale_book_var.get().strip()
            if not label or " | " not in label:
                raise ValueError("Select a book.")
            isbn = label.split(" | ", 1)[0].strip()
            qty = int(self.sale_qty_var.get().strip())
            if qty <= 0:
                raise ValueError("Quantity must be positive.")
            book = next((b for b in self.system.search_books(query=isbn) if b.isbn == isbn), None)
            if book is None:
                raise KeyError("Book not found.")
            already = sum(q for i, q in self.cart if i == isbn)
            if already + qty > book.quantity:
                raise ValueError(f"Only {book.quantity} in stock.")
            self.cart.append((isbn, qty))
            self._refresh_cart()
        except ValueError as e:
            messagebox.showerror("Cart Error", str(e))
        except KeyError as e:
            messagebox.showerror("Cart Error", str(e))

    def _on_clear_cart(self) -> None:
        self.cart.clear()
        self._refresh_cart()

    def _on_checkout(self) -> None:
        try:
            cust_label = self.sale_cust_var.get().strip()
            if not cust_label or " - " not in cust_label:
                raise ValueError("Select a customer.")
            cid = cust_label.split(" - ", 1)[0].strip()
            order = self.system.checkout(cid, self.cart)

            self.receipt_text.config(state=tk.NORMAL)
            self.receipt_text.delete("1.0", tk.END)
            self.receipt_text.insert(tk.END, order.generate_receipt())
            self.receipt_text.config(state=tk.DISABLED)

            self.cart.clear()
            self._refresh_all()
            messagebox.showinfo("Done", f"Order {order.order_id} completed.")
        except ValueError as e:
            messagebox.showerror("Checkout Error", str(e))

    def _on_register_customer(self) -> None:
        try:
            self.system.register_customer(self.cust_id_var.get(), self.cust_name_var.get(), self.cust_contact_var.get())
            self.cust_id_var.set("")
            self.cust_name_var.set("")
            self.cust_contact_var.set("")
            self._refresh_customers()
            self._refresh_sales_combos()
            messagebox.showinfo("Success", "Customer registered.")
        except ValueError as e:
            messagebox.showerror("Error", str(e))

    def _refresh_all(self) -> None:
        cats = self.system.get_categories()
        self.cat_combo["values"] = cats
        if self.cat_var.get() not in cats:
            self.cat_var.set("All")

        all_books = self.system.search_books()
        self.catalog_counter_var.set(f"إجمالي الكتب: {len(all_books)}")

        self._refresh_books_view()
        self._refresh_customers()
        self._refresh_sales_combos()
        self._refresh_cart()
        self._refresh_reports()

    def _refresh_books_view(self) -> None:
        filtered = self.system.search_books(query=self.search_var.get(), category=self.cat_var.get())
        self._render_book_cards(filtered)

        for row in self.books_tree.get_children():
            self.books_tree.delete(row)
        for b in filtered:
            self.books_tree.insert("", tk.END, values=(b.isbn, b.title, b.author, b.category, f"{b.price:.2f}", b.quantity))

    def _refresh_customers(self) -> None:
        for row in self.cust_tree.get_children():
            self.cust_tree.delete(row)
        for c in self.system.list_customers():
            self.cust_tree.insert("", tk.END, values=(c.customer_id, c.name, c.contact, len(c.order_ids)))

    def _refresh_sales_combos(self) -> None:
        cust_vals = [f"{c.customer_id} - {c.name}" for c in self.system.list_customers()]
        self.sale_cust_combo["values"] = cust_vals
        if cust_vals and not self.sale_cust_var.get():
            self.sale_cust_var.set(cust_vals[0])

        book_vals = [f"{b.isbn} | {b.title} (${b.price:.2f}, stock: {b.quantity})" for b in self.system.search_books()]
        self.sale_book_combo["values"] = book_vals
        if book_vals and self.sale_book_var.get() not in book_vals:
            self.sale_book_var.set(book_vals[0])

    def _refresh_cart(self) -> None:
        self.cart_list.delete(0, tk.END)
        total = 0.0
        for isbn, qty in self.cart:
            book = next((b for b in self.system.search_books(query=isbn) if b.isbn == isbn), None)
            title = book.title if book else isbn
            price = book.price if book else 0.0
            sub = round(price * qty, 2)
            total += sub
            self.cart_list.insert(tk.END, f"{title} x{qty} = ${sub:.2f}")
        self.cart_total_var.set(f"Total: ${total:.2f}")

    def _refresh_reports(self) -> None:
        self.alerts_list.delete(0, tk.END)
        for b in self.system.get_low_stock_alerts(threshold=5):
            st = "OUT" if b.quantity == 0 else f"LOW ({b.quantity})"
            self.alerts_list.insert(tk.END, f"[{st}] {b.title} - {b.isbn}")

        self.bestsellers_list.delete(0, tk.END)
        try:
            rep = self.system.get_sales_report()
            self.report_summary_var.set(
                f"Total Orders: {rep['total_orders']}  |  Total Revenue: ${float(rep['total_revenue']):.2f}"  # type: ignore[arg-type]
            )
            best = rep.get("best_sellers", [])
            if isinstance(best, list) and best:
                for item in best:
                    if isinstance(item, dict):
                        self.bestsellers_list.insert(tk.END, f"{item['title']} — {item['units_sold']} sold")
            else:
                self.bestsellers_list.insert(tk.END, "No sales recorded yet.")
        except PermissionError:
            self.report_summary_var.set("Sales Report: Restricted to Admin role.")
            self.bestsellers_list.insert(tk.END, "Switch role to Admin to view sales report.")


# ==========================================
# 6. Main Entry Point
# ==========================================
def main() -> None:
    root = tk.Tk()
    system = BookshopSystem(StorageManager("bookshop_catalog.json"))
    BookshopGUI(root, system)
    root.mainloop()


if __name__ == "__main__":
    main()