"""Tests for kobo.py module."""


from kobo_library_checker.kobo import _parse_wishlist, _parse_wishlist_item
from kobo_library_checker.models import WishlistBook


class TestParseWishlistItem:
    """Tests for _parse_wishlist_item function."""

    def test_parse_basic_item(self) -> None:
        """Test parsing a basic wishlist item."""
        item = {
            "Title": "The Martian",
            "Author": "Andy Weir",
            "ISBN": "9780553418026",
            "RevisionId": "book123",
        }
        result = _parse_wishlist_item(item)

        assert result is not None
        assert result.title == "The Martian"
        assert result.author == "Andy Weir"
        assert result.isbn == "9780553418026"
        assert result.kobo_id == "book123"

    def test_parse_item_with_lowercase_keys(self) -> None:
        """Test parsing an item with lowercase keys."""
        item = {
            "title": "Artemis",
            "author": "Andy Weir",
            "isbn": "9780553448122",
            "id": "book456",
        }
        result = _parse_wishlist_item(item)

        assert result is not None
        assert result.title == "Artemis"
        assert result.author == "Andy Weir"
        assert result.isbn == "9780553448122"
        assert result.kobo_id == "book456"

    def test_parse_item_with_contributors(self) -> None:
        """Test parsing an item with Contributors list instead of Author."""
        item = {
            "Title": "Project Hail Mary",
            "Contributors": [
                {"Name": "Andy Weir"},
                {"Name": "Ray Porter"},
            ],
            "ISBN": "9780593135204",
        }
        result = _parse_wishlist_item(item)

        assert result is not None
        assert result.title == "Project Hail Mary"
        assert result.author == "Andy Weir, Ray Porter"

    def test_parse_item_missing_author(self) -> None:
        """Test parsing an item without author info."""
        item = {
            "Title": "Unknown Book",
            "ISBN": "1234567890",
        }
        result = _parse_wishlist_item(item)

        assert result is not None
        assert result.author == "Unknown Author"

    def test_parse_item_missing_title(self) -> None:
        """Test that items without title return None."""
        item = {
            "Author": "Some Author",
            "ISBN": "1234567890",
        }
        result = _parse_wishlist_item(item)

        assert result is None

    def test_parse_non_dict_returns_none(self) -> None:
        """Test that non-dict items return None."""
        result = _parse_wishlist_item("not a dict")
        assert result is None

        result = _parse_wishlist_item(None)
        assert result is None


class TestParseWishlist:
    """Tests for _parse_wishlist function."""

    def test_parse_empty_wishlist(self) -> None:
        """Test parsing empty wishlist."""
        assert _parse_wishlist(None) == []
        assert _parse_wishlist([]) == []

    def test_parse_wishlist_list(self, mock_wishlist_response: list[dict]) -> None:
        """Test parsing a list of wishlist items."""
        result = _parse_wishlist(mock_wishlist_response)

        assert len(result) == 2
        assert result[0].title == "Project Hail Mary"
        assert result[1].title == "The Martian"

    def test_parse_wishlist_filters_invalid_items(self) -> None:
        """Test that invalid items are filtered out."""
        data = [
            {"Title": "Valid Book", "Author": "Valid Author"},
            {"Author": "No Title"},
            "invalid",
            {"Title": "Another Valid", "Author": "Author Two"},
        ]
        result = _parse_wishlist(data)

        assert len(result) == 2
        assert result[0].title == "Valid Book"
        assert result[1].title == "Another Valid"


class TestWishlistBook:
    """Tests for WishlistBook model."""

    def test_search_query(self, sample_book: WishlistBook) -> None:
        """Test search query generation."""
        query = sample_book.search_query()
        assert "Project Hail Mary" in query
        assert "Andy Weir" in query
