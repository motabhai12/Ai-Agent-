"""Domain models for Athenaeum Library Management System."""

from dataclasses import dataclass, field
from datetime import date
from typing import Any, Dict, List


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
