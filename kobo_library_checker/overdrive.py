"""OverDrive/Libby library search integration."""

import logging
import os
import time
from typing import Any
from urllib.parse import quote_plus

import requests

from .models import AvailabilityStatus, LibraryResult, WishlistBook

logger = logging.getLogger(__name__)

LIBRARIES: dict[str, str] = {
    "cambridgeshire": "cambridgeshire",
    "suffolk": "suffolklibraries",
}

USER_AGENT = "kobo-library-checker/1.0"
REQUEST_DELAY = 0.5


class OverDriveClient:
    """Client for searching OverDrive library catalogs."""

    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})
        self._last_request_time: float = 0

        self._client_id = os.getenv("OVERDRIVE_CLIENT_ID")
        self._client_secret = os.getenv("OVERDRIVE_CLIENT_SECRET")
        self._access_token: str | None = None

    def _rate_limit(self) -> None:
        """Enforce rate limiting between requests."""
        elapsed = time.time() - self._last_request_time
        if elapsed < REQUEST_DELAY:
            time.sleep(REQUEST_DELAY - elapsed)
        self._last_request_time = time.time()

    def has_api_credentials(self) -> bool:
        """Check if OAuth2 API credentials are configured."""
        return bool(self._client_id and self._client_secret)

    def _get_access_token(self) -> str | None:
        """Obtain OAuth2 access token from OverDrive API."""
        if self._access_token:
            return self._access_token

        if not self.has_api_credentials():
            return None

        try:
            self._rate_limit()
            response = self.session.post(
                "https://oauth.overdrive.com/token",
                data={"grant_type": "client_credentials"},
                auth=(self._client_id, self._client_secret),  # type: ignore[arg-type]
                timeout=30,
            )
            response.raise_for_status()
            data = response.json()
            self._access_token = data.get("access_token")
            return self._access_token
        except requests.RequestException as e:
            logger.warning(f"Failed to obtain OverDrive access token: {e}")
            return None

    def search_library(self, book: WishlistBook, library_key: str) -> LibraryResult:
        """
        Search for a book in a specific library.

        Args:
            book: The book to search for.
            library_key: Key from LIBRARIES dict (e.g., 'cambridgeshire').

        Returns:
            LibraryResult with availability information.
        """
        library_subdomain = LIBRARIES.get(library_key)
        if not library_subdomain:
            return LibraryResult(
                library_name=library_key,
                status=AvailabilityStatus.ERROR,
                error_message=f"Unknown library: {library_key}",
            )

        if self.has_api_credentials():
            return self._search_via_api(book, library_key, library_subdomain)
        return self._search_via_web(book, library_key, library_subdomain)

    def _search_via_web(
        self, book: WishlistBook, library_key: str, library_subdomain: str
    ) -> LibraryResult:
        """Search using OverDrive Thunder API."""
        query = book.search_query()
        encoded_query = quote_plus(query)

        url = (
            f"https://thunder.api.overdrive.com/v2/libraries/{library_subdomain}/media"
            f"?query={encoded_query}&format=ebook-overdrive"
        )

        try:
            self._rate_limit()
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            data = response.json()
            return self._parse_web_results(data, book, library_key, library_subdomain)
        except requests.Timeout:
            return LibraryResult(
                library_name=library_key,
                status=AvailabilityStatus.ERROR,
                error_message="Request timed out",
            )
        except requests.RequestException as e:
            logger.debug(f"Web search failed for {library_key}: {e}")
            return LibraryResult(
                library_name=library_key,
                status=AvailabilityStatus.ERROR,
                error_message=str(e),
            )
        except ValueError as e:
            logger.debug(f"Failed to parse JSON from {library_key}: {e}")
            return LibraryResult(
                library_name=library_key,
                status=AvailabilityStatus.ERROR,
                error_message="Invalid response from library",
            )

    def _parse_web_results(
        self,
        data: dict[str, Any],
        book: WishlistBook,
        library_key: str,
        library_subdomain: str,
    ) -> LibraryResult:
        """Parse web search results and find matching book."""
        items = data.get("items") or data.get("products") or []

        if not items:
            return LibraryResult(
                library_name=library_key,
                status=AvailabilityStatus.NOT_FOUND,
            )

        best_match = self._find_best_match(items, book)

        if not best_match:
            return LibraryResult(
                library_name=library_key,
                status=AvailabilityStatus.NOT_FOUND,
            )

        return self._extract_availability(best_match, library_key, library_subdomain)

    def _find_best_match(
        self, items: list[dict[str, Any]], book: WishlistBook
    ) -> dict[str, Any] | None:
        """Find the best matching item from search results."""
        book_title_lower = book.title.lower()
        book_author_lower = book.author.lower()
        book_title_words = set(self._get_significant_words(book_title_lower))

        for item in items:
            title = (item.get("title") or item.get("Title") or "").lower()
            author = self._get_item_author(item).lower()

            # Exact ISBN match is most reliable
            if book.isbn:
                item_isbn = item.get("isbn") or item.get("ISBN") or ""
                if item_isbn and book.isbn in str(item_isbn):
                    return item

            # Check title similarity using word overlap
            item_title_words = set(self._get_significant_words(title))
            if not book_title_words or not item_title_words:
                continue

            # Require most title words to match
            common_words = book_title_words & item_title_words
            title_match_ratio = len(common_words) / len(book_title_words)

            # Also check if one title contains the other (for subtitles)
            title_contains = book_title_lower in title or title in book_title_lower

            # Require strong title match (>= 70% word overlap or containment)
            title_match = title_match_ratio >= 0.7 or title_contains

            # Check author - at least one significant word must match
            author_words = self._get_significant_words(book_author_lower)
            author_match = any(word in author for word in author_words)

            if title_match and author_match:
                return item

        # Don't return a wrong book - better to show "not found"
        return None

    def _get_significant_words(self, text: str) -> list[str]:
        """Extract significant words from text, filtering out common words."""
        stop_words = {"the", "a", "an", "of", "and", "in", "on", "at", "to", "for", "is", "by"}
        words = text.split()
        return [w for w in words if len(w) > 2 and w not in stop_words]

    def _get_item_author(self, item: dict[str, Any]) -> str:
        """Extract author from search result item."""
        # Thunder API uses firstCreatorName
        author = item.get("firstCreatorName")
        if author:
            return str(author)

        author = item.get("author") or item.get("Author")
        if author:
            return str(author)

        creators = item.get("creators") or item.get("Creators") or []
        if creators and isinstance(creators, list):
            names = [c.get("name", c.get("Name", "")) for c in creators if isinstance(c, dict)]
            return ", ".join(filter(None, names))

        return ""

    def _extract_availability(
        self, item: dict[str, Any], library_key: str, library_subdomain: str
    ) -> LibraryResult:
        """Extract availability information from a search result item."""
        is_available = item.get("isAvailable", item.get("availableCopies", 0) > 0)
        available_copies = item.get("availableCopies")
        if available_copies is None:
            available_copies = item.get("AvailableCopies")
        total_copies = item.get("ownedCopies")
        if total_copies is None:
            total_copies = item.get("OwnedCopies")
        wait_time = item.get("estimatedWaitDays") or item.get("EstimatedWaitDays")

        item_id = item.get("id") or item.get("Id") or item.get("reserveId")
        url = None
        if item_id:
            url = f"https://{library_subdomain}.overdrive.com/media/{item_id}"

        if is_available:
            status = AvailabilityStatus.AVAILABLE
        elif total_copies and total_copies > 0:
            status = AvailabilityStatus.WAITLIST
        else:
            status = AvailabilityStatus.NOT_FOUND

        return LibraryResult(
            library_name=library_key,
            status=status,
            available_copies=int(available_copies) if available_copies is not None else None,
            total_copies=int(total_copies) if total_copies is not None else None,
            wait_time=f"{wait_time} days" if wait_time else None,
            url=url,
        )

    def _search_via_api(
        self, book: WishlistBook, library_key: str, library_subdomain: str
    ) -> LibraryResult:
        """Search using authenticated OAuth2 API."""
        token = self._get_access_token()
        if not token:
            logger.info("Falling back to web search due to token failure")
            return self._search_via_web(book, library_key, library_subdomain)

        query = book.search_query()
        encoded_query = quote_plus(query)

        url = f"https://api.overdrive.com/v1/libraries/{library_subdomain}/media?q={encoded_query}"

        try:
            self._rate_limit()
            response = self.session.get(
                url,
                headers={"Authorization": f"Bearer {token}"},
                timeout=30,
            )
            response.raise_for_status()
            data = response.json()
            products = data.get("products") or data.get("items") or []

            if not products:
                return LibraryResult(
                    library_name=library_key,
                    status=AvailabilityStatus.NOT_FOUND,
                )

            best_match = self._find_best_match(products, book)
            if not best_match:
                return LibraryResult(
                    library_name=library_key,
                    status=AvailabilityStatus.NOT_FOUND,
                )

            return self._extract_availability(best_match, library_key, library_subdomain)
        except requests.RequestException as e:
            logger.warning(f"API search failed, falling back to web: {e}")
            return self._search_via_web(book, library_key, library_subdomain)

    def search_all_libraries(self, book: WishlistBook) -> list[LibraryResult]:
        """
        Search for a book in all configured libraries.

        Args:
            book: The book to search for.

        Returns:
            List of LibraryResult for each library.
        """
        results: list[LibraryResult] = []
        for library_key in LIBRARIES:
            result = self.search_library(book, library_key)
            results.append(result)
        return results


def search_book(book: WishlistBook, library: str | None = None) -> list[LibraryResult]:
    """
    Search for a book in library catalogs.

    Args:
        book: The book to search for.
        library: Specific library to search, or None for all.

    Returns:
        List of LibraryResult objects.
    """
    client = OverDriveClient()

    if library:
        return [client.search_library(book, library)]
    return client.search_all_libraries(book)
