"""Library Service — Business logic enforcing loans, waitlists, and overdue fines."""

from datetime import date, timedelta
from typing import Optional
import uuid

from models.library import Book, Loan, Member
from repositories.memory_repos import (
    BookRepository,
    InMemoryBookRepository,
    InMemoryLoanRepository,
    InMemoryMemberRepository,
    LoanRepository,
    MemberRepository,
)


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
