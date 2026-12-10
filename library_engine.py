"""Athenaeum Library Management System - Backend Repository, Service & REST Controller.

Strictly adheres to skills/backend/SKILL.md:
- Repository Pattern (abstract repositories + in-memory implementations)
- Service Layer Pattern (LibraryService with dependency injection & domain invariants)
- RESTful Resource Controller & optional HTTP server (--serve)
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field, asdict
from datetime import date, timedelta
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
import argparse
import json
import uuid


# =========================================================
# Domain Models
# =========================================================

@dataclass
class Book:
    isbn: str
    title: str
    author: str
    genre: str
    totalCopies: int
    availableCopies: int
    waitlist: List[str] = field(default_factory=list)


@dataclass
class Member:
    memberId: str
    displayName: str
    tier: str = "Standard"
    unpaidFine: float = 0.0


@dataclass
class Loan:
    loanId: str
    isbn: str
    bookTitle: str
    memberId: str
    issuedDate: date
    dueDate: date
    issuedDays: int = 14
    status: str = "ACTIVE"  # ACTIVE | RETURNED
    fineAssessed: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "loanId": self.loanId,
            "isbn": self.isbn,
            "bookTitle": self.bookTitle,
            "memberId": self.memberId,
            "issuedDate": self.issuedDate.isoformat(),
            "dueDate": self.dueDate.isoformat(),
            "issuedDays": self.issuedDays,
            "status": self.status,
            "fineAssessed": self.fineAssessed,
        }


# =========================================================
# Repository Layer (Abstract Interfaces + In-Memory Store)
# =========================================================

class BookRepository(ABC):
    @abstractmethod
    def find_all(self, genre: Optional[str] = None, query: Optional[str] = None) -> List[Book]: ...

    @abstractmethod
    def find_by_isbn(self, isbn: str) -> Optional[Book]: ...

    @abstractmethod
    def save(self, book: Book) -> Book: ...


class MemberRepository(ABC):
    @abstractmethod
    def find_all(self) -> List[Member]: ...

    @abstractmethod
    def find_by_id(self, member_id: str) -> Optional[Member]: ...

    @abstractmethod
    def save(self, member: Member) -> Member: ...


class LoanRepository(ABC):
    @abstractmethod
    def find_all(self) -> List[Loan]: ...

    @abstractmethod
    def find_by_id(self, loan_id: str) -> Optional[Loan]: ...

    @abstractmethod
    def find_active_by_member(self, member_id: str) -> List[Loan]: ...

    @abstractmethod
    def save(self, loan: Loan) -> Loan: ...


class InMemoryBookRepository(BookRepository):
    def __init__(self):
        self._books: Dict[str, Book] = {}

    def find_all(self, genre: Optional[str] = None, query: Optional[str] = None) -> List[Book]:
        results = list(self._books.values())
        if genre and genre.lower() != "all":
            results = [b for b in results if b.genre.lower() == genre.lower()]
        if query:
            q = query.lower().strip()
            results = [
                b for b in results
                if q in b.title.lower() or q in b.author.lower() or q in b.isbn.lower()
            ]
        return results

    def find_by_isbn(self, isbn: str) -> Optional[Book]:
        return self._books.get(isbn)

    def save(self, book: Book) -> Book:
        self._books[book.isbn] = book
        return book


class InMemoryMemberRepository(MemberRepository):
    def __init__(self):
        self._members: Dict[str, Member] = {}

    def find_all(self) -> List[Member]:
        return list(self._members.values())

    def find_by_id(self, member_id: str) -> Optional[Member]:
        return self._members.get(member_id)

    def save(self, member: Member) -> Member:
        self._members[member.memberId] = member
        return member


class InMemoryLoanRepository(LoanRepository):
    def __init__(self):
        self._loans: Dict[str, Loan] = {}

    def find_all(self) -> List[Loan]:
        return list(self._loans.values())

    def find_by_id(self, loan_id: str) -> Optional[Loan]:
        return self._loans.get(loan_id)

    def find_active_by_member(self, member_id: str) -> List[Loan]:
        return [
            loan for loan in self._loans.values()
            if loan.memberId == member_id and loan.status == "ACTIVE"
        ]

    def save(self, loan: Loan) -> Loan:
        self._loans[loan.loanId] = loan
        return loan


# =========================================================
# Service Layer (Business Logic & Invariants)
# =========================================================

class LibraryService:
    """Core domain service enforcing circulation limits, waitlist, and fine invariants."""

    MAX_ACTIVE_LOANS = 5
    DAILY_OVERDUE_FINE = 1.0

    def __init__(
        self,
        book_repo: BookRepository,
        member_repo: MemberRepository,
        loan_repo: LoanRepository,
    ):
        self.book_repo = book_repo
        self.member_repo = member_repo
        self.loan_repo = loan_repo

    def add_book(self, isbn: str, title: str, author: str, genre: str, total_copies: int) -> Book:
        clean_isbn = isbn.strip()
        if not clean_isbn or len(clean_isbn) < 10:
            raise ValueError("ISBN must be at least 10 characters.")
        if not title.strip() or not author.strip():
            raise ValueError("Book title and author are required.")
        if total_copies < 1:
            raise ValueError("Total copies must be at least 1.")
        if self.book_repo.find_by_isbn(clean_isbn):
            raise ValueError(f"Book with ISBN '{clean_isbn}' already exists.")

        book = Book(
            isbn=clean_isbn,
            title=title.strip(),
            author=author.strip(),
            genre=genre.strip() or "General",
            totalCopies=total_copies,
            availableCopies=total_copies,
        )
        return self.book_repo.save(book)

    def issue_book(
        self,
        isbn: str,
        member_id: str,
        loan_days: int = 14,
        issued_date: Optional[date] = None,
    ) -> Loan:
        if loan_days < 1 or loan_days > 30:
            raise ValueError("Loan duration must be between 1 and 30 days.")

        book = self.book_repo.find_by_isbn(isbn)
        if not book:
            raise KeyError(f"Book with ISBN '{isbn}' not found.")

        member = self.member_repo.find_by_id(member_id)
        if not member:
            raise KeyError(f"Member '{member_id}' not found.")

        if book.availableCopies <= 0:
            raise RuntimeError(f"Book '{book.title}' has no available copies; join the waitlist instead.")

        active_loans = self.loan_repo.find_active_by_member(member_id)
        if len(active_loans) >= self.MAX_ACTIVE_LOANS:
            raise RuntimeError(f"Member '{member_id}' reached the maximum limit of {self.MAX_ACTIVE_LOANS} active loans.")

        if any(loan.isbn == isbn for loan in active_loans):
            raise RuntimeError(f"Member '{member_id}' already has an active loan for ISBN '{isbn}'.")

        start = issued_date or date.today()
        book.availableCopies -= 1
        if member_id in book.waitlist:
            book.waitlist.remove(member_id)
        self.book_repo.save(book)

        loan = Loan(
            loanId=f"LN-{uuid.uuid4().hex[:6].upper()}",
            isbn=book.isbn,
            bookTitle=book.title,
            memberId=member_id,
            issuedDate=start,
            dueDate=start + timedelta(days=loan_days),
            issuedDays=loan_days,
            status="ACTIVE",
            fineAssessed=0.0,
        )
        return self.loan_repo.save(loan)

    def return_book(
        self,
        loan_id: str,
        return_date: Optional[date] = None,
        days_overdue_override: Optional[int] = None,
    ) -> Loan:
        loan = self.loan_repo.find_by_id(loan_id)
        if not loan:
            raise KeyError(f"Loan '{loan_id}' not found.")
        if loan.status != "ACTIVE":
            raise RuntimeError(f"Loan '{loan_id}' has already been returned.")

        if days_overdue_override is not None:
            if days_overdue_override < 0:
                raise ValueError("Days overdue cannot be negative.")
            overdue_days = days_overdue_override
        else:
            actual_return = return_date or date.today()
            overdue_days = max(0, (actual_return - loan.dueDate).days)

        fine = round(overdue_days * self.DAILY_OVERDUE_FINE, 2)
        loan.status = "RETURNED"
        loan.fineAssessed = fine
        self.loan_repo.save(loan)

        book = self.book_repo.find_by_isbn(loan.isbn)
        if book:
            book.availableCopies = min(book.totalCopies, book.availableCopies + 1)
            self.book_repo.save(book)

        if fine > 0:
            member = self.member_repo.find_by_id(loan.memberId)
            if member:
                member.unpaidFine = round(member.unpaidFine + fine, 2)
                self.member_repo.save(member)

        return loan

    def reserve_book(self, isbn: str, member_id: str) -> Book:
        book = self.book_repo.find_by_isbn(isbn)
        if not book:
            raise KeyError(f"Book with ISBN '{isbn}' not found.")
        if not self.member_repo.find_by_id(member_id):
            raise KeyError(f"Member '{member_id}' not found.")
        if book.availableCopies > 0:
            raise RuntimeError("Book is currently available on shelf; borrow it directly instead of waitlisting.")
        if member_id in book.waitlist:
            raise RuntimeError(f"Member '{member_id}' is already on the waitlist for '{book.title}'.")

        book.waitlist.append(member_id)
        return self.book_repo.save(book)

    def pay_fine(self, member_id: str, amount: Optional[float] = None) -> Member:
        member = self.member_repo.find_by_id(member_id)
        if not member:
            raise KeyError(f"Member '{member_id}' not found.")
        if member.unpaidFine <= 0:
            raise ValueError("Member has no unpaid fines.")

        payment = member.unpaidFine if amount is None else round(amount, 2)
        if payment <= 0 or payment > member.unpaidFine:
            raise ValueError(f"Payment amount must be between $0.01 and ${member.unpaidFine:.2f}.")

        member.unpaidFine = round(member.unpaidFine - payment, 2)
        return self.member_repo.save(member)


def create_seeded_service() -> LibraryService:
    """Builds a LibraryService pre-populated with synthetic domain inventory."""
    book_repo = InMemoryBookRepository()
    member_repo = InMemoryMemberRepository()
    loan_repo = InMemoryLoanRepository()

    seed_books = [
        Book("978-0132350884", "Clean Code: A Handbook of Agile Software Craftsmanship", "Robert C. Martin", "Software Engineering", 3, 2),
        Book("978-0135957059", "The Pragmatic Programmer", "David Thomas & Andrew Hunt", "Software Engineering", 2, 0, ["LIB-MEM-102"]),
        Book("978-1449373320", "Designing Data-Intensive Applications", "Martin Kleppmann", "Architecture", 4, 3),
        Book("978-0262033848", "Introduction to Algorithms", "Thomas H. Cormen", "Data & AI", 2, 2),
        Book("978-0141439518", "Pride and Prejudice", "Jane Austen", "Classic Literature", 3, 3),
    ]
    for b in seed_books:
        book_repo.save(b)

    for m in [
        Member("LIB-MEM-101", "Patron Alpha", "Standard", 0.0),
        Member("LIB-MEM-102", "Patron Beta", "Scholar", 2.0),
        Member("LIB-MEM-103", "Patron Gamma", "Faculty", 0.0),
    ]:
        member_repo.save(m)

    today = date.today()
    for ln in [
        Loan("LN-9001", "978-0132350884", "Clean Code: A Handbook of Agile Software Craftsmanship", "LIB-MEM-101", today, today + timedelta(days=14)),
        Loan("LN-9002", "978-0135957059", "The Pragmatic Programmer", "LIB-MEM-101", today, today + timedelta(days=14)),
        Loan("LN-9003", "978-0135957059", "The Pragmatic Programmer", "LIB-MEM-103", today, today + timedelta(days=14)),
        Loan("LN-9004", "978-1449373320", "Designing Data-Intensive Applications", "LIB-MEM-102", today, today + timedelta(days=14)),
    ]:
        loan_repo.save(ln)

    return LibraryService(book_repo, member_repo, loan_repo)


# =========================================================
# RESTful Controller Layer
# =========================================================

class LibraryController:
    """Maps RESTful HTTP routes to LibraryService methods with uniform status codes."""

    def __init__(self, service: LibraryService):
        self.service = service

    def handle_request(self, method: str, path: str, body: Optional[Dict[str, Any]] = None) -> Tuple[int, Any]:
        payload = body or {}
        try:
            if method == "GET" and path == "/api/books":
                return 200, [asdict(b) for b in self.service.book_repo.find_all()]

            if method == "POST" and path == "/api/books":
                book = self.service.add_book(
                    isbn=payload.get("isbn", ""),
                    title=payload.get("title", ""),
                    author=payload.get("author", ""),
                    genre=payload.get("genre", "General"),
                    total_copies=int(payload.get("totalCopies", 1)),
                )
                return 201, asdict(book)

            if method == "GET" and path == "/api/loans":
                return 200, [ln.to_dict() for ln in self.service.loan_repo.find_all()]

            if method == "POST" and path == "/api/loans":
                loan = self.service.issue_book(
                    isbn=payload.get("isbn", ""),
                    member_id=payload.get("memberId", ""),
                    loan_days=int(payload.get("issuedDays", 14)),
                )
                return 201, loan.to_dict()

            if method == "POST" and path.startswith("/api/loans/") and path.endswith("/return"):
                loan_id = path.split("/")[3]
                loan = self.service.return_book(
                    loan_id=loan_id,
                    days_overdue_override=int(payload.get("daysOverdue", 0)),
                )
                return 200, loan.to_dict()

            if method == "POST" and path.startswith("/api/books/") and path.endswith("/reserve"):
                isbn = path.split("/")[3]
                book = self.service.reserve_book(isbn=isbn, member_id=payload.get("memberId", ""))
                return 200, asdict(book)

            if method == "GET" and path == "/api/members":
                return 200, [asdict(m) for m in self.service.member_repo.find_all()]

            if method == "POST" and path.startswith("/api/members/") and path.endswith("/pay-fine"):
                member_id = path.split("/")[3]
                member = self.service.pay_fine(member_id=member_id, amount=payload.get("amount"))
                return 200, asdict(member)

            return 404, {"error": f"Route {method} {path} not found"}
        except KeyError as ke:
            return 404, {"error": str(ke)}
        except (ValueError, RuntimeError) as err:
            return 400, {"error": str(err)}


def serve_library(port: int = 8080):
    """Starts a local HTTP server serving the Liquid Glass UI and RESTful /api endpoints."""
    controller = LibraryController(create_seeded_service())
    static_dir = Path(__file__).resolve().parent / "library"

    class LibraryHandler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(static_dir), **kwargs)

        def _send_json(self, status: int, data: Any):
            raw = json.dumps(data).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            if self.path.startswith("/api/"):
                status, data = controller.handle_request("GET", self.path)
                self._send_json(status, data)
                return
            super().do_GET()

        def do_POST(self):
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length).decode("utf-8")) if length > 0 else {}
            status, data = controller.handle_request("POST", self.path, body)
            self._send_json(status, data)

    server = ThreadingHTTPServer(("127.0.0.1", port), LibraryHandler)
    print(f"Athenaeum LMS running at http://127.0.0.1:{port}")
    server.serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Athenaeum Library Management Backend")
    parser.add_argument("--serve", action="store_true", help="Run REST API & static HTTP server")
    parser.add_argument("--port", type=int, default=8080, help="HTTP server port")
    args = parser.parse_args()
    if args.serve:
        serve_library(args.port)
