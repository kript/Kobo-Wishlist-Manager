"""Tests for overdrive.py module."""

import responses

from kobo_library_checker.models import AvailabilityStatus, WishlistBook
from kobo_library_checker.overdrive import LIBRARIES, OverDriveClient, search_book

# Base URL for Thunder API
THUNDER_API_BASE = "https://thunder.api.overdrive.com/v2/libraries"


class TestOverDriveClient:
    """Tests for OverDriveClient class."""

    @responses.activate
    def test_search_library_available(
        self,
        sample_book: WishlistBook,
        mock_overdrive_available_response: dict,
    ) -> None:
        """Test searching a library with an available book."""
        responses.add(
            responses.GET,
            f"{THUNDER_API_BASE}/cambridgeshire/media",
            json=mock_overdrive_available_response,
            status=200,
        )

        client = OverDriveClient()
        result = client.search_library(sample_book, "cambridgeshire")

        assert result.library_name == "cambridgeshire"
        assert result.status == AvailabilityStatus.AVAILABLE
        assert result.available_copies == 2
        assert result.total_copies == 5

    @responses.activate
    def test_search_library_waitlist(
        self,
        sample_book: WishlistBook,
        mock_overdrive_waitlist_response: dict,
    ) -> None:
        """Test searching a library with a book on waitlist."""
        responses.add(
            responses.GET,
            f"{THUNDER_API_BASE}/cambridgeshire/media",
            json=mock_overdrive_waitlist_response,
            status=200,
        )

        client = OverDriveClient()
        result = client.search_library(sample_book, "cambridgeshire")

        assert result.library_name == "cambridgeshire"
        assert result.status == AvailabilityStatus.WAITLIST
        assert result.available_copies == 0
        assert result.wait_time == "14 days"

    @responses.activate
    def test_search_library_not_found(
        self,
        sample_book: WishlistBook,
        mock_overdrive_empty_response: dict,
    ) -> None:
        """Test searching a library with no results."""
        responses.add(
            responses.GET,
            f"{THUNDER_API_BASE}/cambridgeshire/media",
            json=mock_overdrive_empty_response,
            status=200,
        )

        client = OverDriveClient()
        result = client.search_library(sample_book, "cambridgeshire")

        assert result.library_name == "cambridgeshire"
        assert result.status == AvailabilityStatus.NOT_FOUND

    @responses.activate
    def test_search_library_error(self, sample_book: WishlistBook) -> None:
        """Test handling of HTTP errors."""
        responses.add(
            responses.GET,
            f"{THUNDER_API_BASE}/cambridgeshire/media",
            status=500,
        )

        client = OverDriveClient()
        result = client.search_library(sample_book, "cambridgeshire")

        assert result.library_name == "cambridgeshire"
        assert result.status == AvailabilityStatus.ERROR

    def test_search_unknown_library(self, sample_book: WishlistBook) -> None:
        """Test searching an unknown library."""
        client = OverDriveClient()
        result = client.search_library(sample_book, "unknown_library")

        assert result.library_name == "unknown_library"
        assert result.status == AvailabilityStatus.ERROR
        assert "Unknown library" in (result.error_message or "")

    @responses.activate
    def test_search_all_libraries(
        self,
        sample_book: WishlistBook,
        mock_overdrive_available_response: dict,
        mock_overdrive_waitlist_response: dict,
    ) -> None:
        """Test searching all libraries."""
        responses.add(
            responses.GET,
            f"{THUNDER_API_BASE}/cambridgeshire/media",
            json=mock_overdrive_available_response,
            status=200,
        )
        responses.add(
            responses.GET,
            f"{THUNDER_API_BASE}/suffolklibraries/media",
            json=mock_overdrive_waitlist_response,
            status=200,
        )

        client = OverDriveClient()
        results = client.search_all_libraries(sample_book)

        assert len(results) == len(LIBRARIES)
        result_by_lib = {r.library_name: r for r in results}
        assert result_by_lib["cambridgeshire"].status == AvailabilityStatus.AVAILABLE
        assert result_by_lib["suffolk"].status == AvailabilityStatus.WAITLIST

    def test_has_api_credentials_false(self) -> None:
        """Test that API credentials check returns False when not set."""
        client = OverDriveClient()
        assert not client.has_api_credentials()


class TestSearchBook:
    """Tests for search_book function."""

    @responses.activate
    def test_search_book_specific_library(
        self,
        sample_book: WishlistBook,
        mock_overdrive_available_response: dict,
    ) -> None:
        """Test searching a specific library."""
        responses.add(
            responses.GET,
            f"{THUNDER_API_BASE}/suffolklibraries/media",
            json=mock_overdrive_available_response,
            status=200,
        )

        results = search_book(sample_book, library="suffolk")

        assert len(results) == 1
        assert results[0].library_name == "suffolk"

    @responses.activate
    def test_search_book_all_libraries(
        self,
        sample_book: WishlistBook,
        mock_overdrive_available_response: dict,
    ) -> None:
        """Test searching all libraries."""
        for subdomain in LIBRARIES.values():
            responses.add(
                responses.GET,
                f"{THUNDER_API_BASE}/{subdomain}/media",
                json=mock_overdrive_available_response,
                status=200,
            )

        results = search_book(sample_book, library=None)

        assert len(results) == len(LIBRARIES)


class TestFindBestMatch:
    """Tests for _find_best_match method."""

    def test_match_by_isbn(self, sample_book: WishlistBook) -> None:
        """Test matching by ISBN."""
        items = [
            {"title": "Wrong Book", "firstCreatorName": "Wrong Author", "isbn": "1111111111"},
            {
                "title": "Project Hail Mary",
                "firstCreatorName": "Andy Weir",
                "isbn": "9780593135204",
            },
        ]

        client = OverDriveClient()
        match = client._find_best_match(items, sample_book)

        assert match is not None
        assert match["isbn"] == "9780593135204"

    def test_match_by_title_and_author(self) -> None:
        """Test matching by title and author."""
        book = WishlistBook(title="The Martian", author="Andy Weir")
        items = [
            {"title": "Different Book", "firstCreatorName": "Different Author"},
            {"title": "The Martian", "firstCreatorName": "Andy Weir"},
        ]

        client = OverDriveClient()
        match = client._find_best_match(items, book)

        assert match is not None
        assert match["title"] == "The Martian"

    def test_no_match_returns_none(self) -> None:
        """Test that no match returns None instead of wrong book."""
        book = WishlistBook(title="Completely Different", author="Unknown")
        items = [
            {"title": "First Book", "firstCreatorName": "First Author"},
            {"title": "Second Book", "firstCreatorName": "Second Author"},
        ]

        client = OverDriveClient()
        match = client._find_best_match(items, book)

        # Should return None rather than a wrong book
        assert match is None
