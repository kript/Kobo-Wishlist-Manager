"""Kobo wishlist integration using kobodl."""

import logging
from typing import Any

from .models import WishlistBook

logger = logging.getLogger(__name__)


class KoboAuthError(Exception):
    """Raised when kobodl is not authenticated."""

    def __init__(self, message: str = "kobodl is not configured or authenticated."):
        self.message = message
        super().__init__(self.message)


def get_wishlist() -> list[WishlistBook]:
    """
    Fetch the user's Kobo wishlist using kobodl.

    Returns:
        List of WishlistBook objects from the user's wishlist.

    Raises:
        KoboAuthError: If kobodl is not configured or authenticated.
    """
    try:
        from kobodl.kobo import Kobo
        from kobodl.settings import Settings
    except ImportError as e:
        raise KoboAuthError("kobodl is not installed. Install it with: pip install kobodl") from e

    try:
        settings = Settings()
        if not settings.UserList.users:
            raise KoboAuthError(
                "No Kobo users configured. Run 'poetry run kobodl user add' to set up your account."
            )
        user = settings.UserList.users[0]
        kobo = Kobo(user)
        kobo.LoadInitializationSettings()
    except KoboAuthError:
        raise
    except Exception as e:
        logger.debug(f"Failed to initialize kobodl: {e}")
        raise KoboAuthError(
            "kobodl is not configured. Run 'poetry run kobodl user add' to set up your account."
        ) from e

    try:
        wishlist_data = kobo.GetMyWishList()
    except Exception as e:
        logger.debug(f"Failed to fetch wishlist: {e}")
        raise KoboAuthError(
            f"Failed to fetch wishlist from Kobo. Ensure you are logged in: {e}"
        ) from e

    return _parse_wishlist(wishlist_data)


def _parse_wishlist(wishlist_data: Any) -> list[WishlistBook]:
    """
    Parse raw wishlist data from kobodl into WishlistBook objects.

    Args:
        wishlist_data: Raw data from kobodl's GetMyWishList()

    Returns:
        List of WishlistBook objects.
    """
    books: list[WishlistBook] = []

    if not wishlist_data:
        return books

    items = wishlist_data if isinstance(wishlist_data, list) else [wishlist_data]

    for item in items:
        book = _parse_wishlist_item(item)
        if book:
            books.append(book)

    logger.info(f"Parsed {len(books)} books from wishlist")
    return books


def _parse_wishlist_item(item: Any) -> WishlistBook | None:
    """
    Parse a single wishlist item into a WishlistBook.

    Args:
        item: A single item from the wishlist data.

    Returns:
        WishlistBook if parsing succeeded, None otherwise.
    """
    if not isinstance(item, dict):
        logger.debug(f"Skipping non-dict wishlist item: {type(item)}")
        return None

    # Handle nested structure from newer kobodl: ProductMetadata.Book
    book_data = item
    if "ProductMetadata" in item:
        book_data = item.get("ProductMetadata", {}).get("Book", {})
        if not book_data:
            logger.debug(f"Skipping wishlist item without Book data: {item}")
            return None

    title = book_data.get("Title") or book_data.get("title")
    if not title:
        logger.debug(f"Skipping wishlist item without title: {item}")
        return None

    author = _extract_author(book_data)
    isbn = book_data.get("ISBN") or book_data.get("isbn")
    # CrossRevisionId is at the top level, not in Book
    kobo_id = (
        item.get("CrossRevisionId")
        or book_data.get("RevisionId")
        or book_data.get("ProductId")
        or book_data.get("id")
    )

    return WishlistBook(
        title=str(title),
        author=author,
        isbn=str(isbn) if isbn else None,
        kobo_id=str(kobo_id) if kobo_id else None,
    )


def _extract_author(item: dict[str, Any]) -> str:
    """Extract author name(s) from a wishlist item."""
    author = item.get("Author") or item.get("author")
    if author:
        return str(author)

    # New kobodl format: Contributors is a comma-separated string
    contributors = item.get("Contributors") or item.get("contributors")
    if contributors:
        if isinstance(contributors, str):
            return contributors
        if isinstance(contributors, list):
            authors = [
                c.get("Name", c.get("name", "")) for c in contributors if isinstance(c, dict)
            ]
            return ", ".join(filter(None, authors))
        return str(contributors)

    # Also check ContributorRoles
    contributor_roles = item.get("ContributorRoles") or []
    if contributor_roles and isinstance(contributor_roles, list):
        authors = [c.get("Name", "") for c in contributor_roles if isinstance(c, dict)]
        return ", ".join(filter(None, authors))

    return "Unknown Author"
