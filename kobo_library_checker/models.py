"""Data models for Kobo Library Checker."""

from dataclasses import dataclass, field
from enum import Enum


class AvailabilityStatus(Enum):
    """Availability status of a book in a library."""

    AVAILABLE = "available"
    WAITLIST = "waitlist"
    NOT_FOUND = "not_found"
    ERROR = "error"


@dataclass
class WishlistBook:
    """A book from the Kobo wishlist."""

    title: str
    author: str
    isbn: str | None = None
    kobo_id: str | None = None

    def search_query(self) -> str:
        """Generate a search query for this book."""
        return f"{self.title} {self.author}"


@dataclass
class LibraryResult:
    """Result of checking a book in a specific library."""

    library_name: str
    status: AvailabilityStatus
    available_copies: int | None = None
    total_copies: int | None = None
    wait_time: str | None = None
    url: str | None = None
    error_message: str | None = None


@dataclass
class BookResult:
    """Complete result for a book across all libraries."""

    book: WishlistBook
    library_results: list[LibraryResult] = field(default_factory=list)

    def is_available_anywhere(self) -> bool:
        """Check if the book is available in any library."""
        return any(r.status == AvailabilityStatus.AVAILABLE for r in self.library_results)

    def is_on_waitlist_anywhere(self) -> bool:
        """Check if the book is on a waitlist in any library."""
        return any(r.status == AvailabilityStatus.WAITLIST for r in self.library_results)

    def best_status(self) -> AvailabilityStatus:
        """Get the best availability status across all libraries."""
        statuses = [r.status for r in self.library_results]
        if AvailabilityStatus.AVAILABLE in statuses:
            return AvailabilityStatus.AVAILABLE
        if AvailabilityStatus.WAITLIST in statuses:
            return AvailabilityStatus.WAITLIST
        if AvailabilityStatus.NOT_FOUND in statuses:
            return AvailabilityStatus.NOT_FOUND
        return AvailabilityStatus.ERROR
