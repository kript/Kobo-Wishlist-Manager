"""Shared pytest fixtures for kobo_library_checker tests."""

import pytest

from kobo_library_checker.models import WishlistBook


@pytest.fixture
def sample_book() -> WishlistBook:
    """A sample book for testing."""
    return WishlistBook(
        title="Project Hail Mary",
        author="Andy Weir",
        isbn="9780593135204",
        kobo_id="abc123",
    )


@pytest.fixture
def sample_books() -> list[WishlistBook]:
    """Multiple sample books for testing."""
    return [
        WishlistBook(
            title="Project Hail Mary",
            author="Andy Weir",
            isbn="9780593135204",
            kobo_id="abc123",
        ),
        WishlistBook(
            title="The Martian",
            author="Andy Weir",
            isbn="9780553418026",
            kobo_id="def456",
        ),
        WishlistBook(
            title="Artemis",
            author="Andy Weir",
            isbn="9780553448122",
            kobo_id="ghi789",
        ),
    ]


@pytest.fixture
def mock_wishlist_response() -> list[dict]:
    """Mock response from kobodl wishlist API."""
    return [
        {
            "Title": "Project Hail Mary",
            "Author": "Andy Weir",
            "ISBN": "9780593135204",
            "RevisionId": "abc123",
        },
        {
            "Title": "The Martian",
            "Contributors": [{"Name": "Andy Weir"}],
            "ISBN": "9780553418026",
            "ProductId": "def456",
        },
    ]


@pytest.fixture
def mock_overdrive_available_response() -> dict:
    """Mock OverDrive response with an available book."""
    return {
        "items": [
            {
                "id": "12345",
                "title": "Project Hail Mary",
                "author": "Andy Weir",
                "isbn": "9780593135204",
                "isAvailable": True,
                "availableCopies": 2,
                "ownedCopies": 5,
            }
        ]
    }


@pytest.fixture
def mock_overdrive_waitlist_response() -> dict:
    """Mock OverDrive response with a book on waitlist."""
    return {
        "items": [
            {
                "id": "12345",
                "title": "Project Hail Mary",
                "author": "Andy Weir",
                "isbn": "9780593135204",
                "isAvailable": False,
                "availableCopies": 0,
                "ownedCopies": 5,
                "estimatedWaitDays": 14,
            }
        ]
    }


@pytest.fixture
def mock_overdrive_empty_response() -> dict:
    """Mock OverDrive response with no results."""
    return {"items": []}
