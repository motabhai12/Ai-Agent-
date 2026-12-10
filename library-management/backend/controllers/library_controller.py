"""RESTful Controller Layer mapping /api routes to LibraryService."""

from dataclasses import asdict
from typing import Any, Dict, Optional, Tuple

from services.library_service import LibraryService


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
