"""Abstract Repository Interfaces & In-Memory Implementations."""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional

from models.library import Book, Loan, Member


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
