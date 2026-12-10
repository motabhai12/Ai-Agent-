"""Automated QA Test Suite for Athenaeum Library Management System."""

from datetime import timedelta
from pathlib import Path
import pytest

from controllers.library_controller import LibraryController
from services.library_service import create_seeded_service

PROJECT_DIR = Path(__file__).resolve().parent.parent.parent


@pytest.fixture
def service():
    return create_seeded_service()


@pytest.fixture
def controller(service):
    return LibraryController(service)


def test_issue_book_decrements_copies_and_creates_active_loan(service):
    book = service.book_repo.find_by_isbn("978-0262033848")
    initial_copies = book.availableCopies

    loan = service.issue_book(isbn="978-0262033848", member_id="LIB-MEM-101", loan_days=14)

    assert loan.loanId.startswith("LN-")
    assert loan.status == "ACTIVE"
    assert service.book_repo.find_by_isbn("978-0262033848").availableCopies == initial_copies - 1


def test_prevent_duplicate_active_loan_for_same_isbn(service):
    with pytest.raises(RuntimeError, match="already has an active loan"):
        service.issue_book(isbn="978-0132350884", member_id="LIB-MEM-101")


def test_prevent_checkout_when_no_copies_available(service):
    with pytest.raises(RuntimeError, match="no available copies"):
        service.issue_book(isbn="978-0135957059", member_id="LIB-MEM-102")


def test_enforce_max_active_loans_limit(service):
    for idx in range(4):
        isbn = f"978-999990000{idx}"
        service.add_book(isbn=isbn, title=f"Book {idx}", author="Author", genre="Data & AI", total_copies=2)
        service.issue_book(isbn=isbn, member_id="LIB-MEM-103")

    service.add_book(isbn="978-9999900009", title="Overflow Book", author="Author", genre="Data & AI", total_copies=2)
    with pytest.raises(RuntimeError, match="maximum limit of 5 active loans"):
        service.issue_book(isbn="978-9999900009", member_id="LIB-MEM-103")


def test_return_book_restores_copy_and_computes_overdue_fine(service):
    loan = service.issue_book(isbn="978-0141439518", member_id="LIB-MEM-103", loan_days=14)
    assert service.book_repo.find_by_isbn("978-0141439518").availableCopies == 2

    returned = service.return_book(loan.loanId, return_date=loan.dueDate + timedelta(days=4))

    assert returned.status == "RETURNED"
    assert returned.fineAssessed == 4.0
    assert service.book_repo.find_by_isbn("978-0141439518").availableCopies == 3
    assert service.member_repo.find_by_id("LIB-MEM-103").unpaidFine == 4.0


def test_waitlist_reservation_and_fine_settlement(service):
    book = service.reserve_book(isbn="978-0135957059", member_id="LIB-MEM-101")
    assert "LIB-MEM-101" in book.waitlist

    with pytest.raises(RuntimeError, match="currently available on shelf"):
        service.reserve_book(isbn="978-0141439518", member_id="LIB-MEM-101")

    member = service.pay_fine("LIB-MEM-102", amount=1.25)
    assert member.unpaidFine == 0.75
    member = service.pay_fine("LIB-MEM-102")
    assert member.unpaidFine == 0.0


def test_restful_controller_routes(controller):
    status, books = controller.handle_request("GET", "/api/books")
    assert status == 200
    assert len(books) >= 5

    status, created = controller.handle_request(
        "POST",
        "/api/books",
        {"isbn": "978-0134685991", "title": "Effective Java", "author": "Joshua Bloch", "genre": "Software Engineering", "totalCopies": 2},
    )
    assert status == 201
    assert created["availableCopies"] == 2

    status, bad_loan = controller.handle_request("POST", "/api/loans", {"isbn": "978-0135957059", "memberId": "LIB-MEM-102"})
    assert status == 400
    assert "error" in bad_loan

    status, missing = controller.handle_request("GET", "/api/unknown")
    assert status == 404


def test_liquid_glass_design_skill_compliance():
    css = (PROJECT_DIR / "frontend" / "css" / "styles.css").read_text(encoding="utf-8")
    assert "backdrop-filter: blur(" in css
    assert "-webkit-backdrop-filter: blur(" in css
    assert "--glass-border:" in css
    assert "--glass-specular:" in css
    assert "--card-bg: rgba(" in css


def test_frontend_skill_patterns_and_privacy_compliance():
    html = (PROJECT_DIR / "frontend" / "index.html").read_text(encoding="utf-8").lower()
    js = (PROJECT_DIR / "frontend" / "js" / "app.js").read_text(encoding="utf-8")

    assert "function createTabs(" in js
    assert "function Card(" in js
    assert "function CardHeader(" in js
    assert "function CardBody(" in js
    assert "async function dataLoader(" in js

    assert "type=\"email\"" not in html
    assert "type=\"tel\"" not in html
    assert "google-analytics" not in html
    assert "googletagmanager" not in html
    assert "https://fonts.googleapis.com" not in html
