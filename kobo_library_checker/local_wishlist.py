"""Local wishlist file for books not yet on Kobo."""

import json
import os
from pathlib import Path

from .models import WishlistBook

DEFAULT_PATH = Path("local-wishlist.json")


def _path() -> Path:
    env = os.getenv("LOCAL_WISHLIST_FILE")
    return Path(env) if env else DEFAULT_PATH


def load() -> list[WishlistBook]:
    """Load books from the local wishlist file. Returns empty list if file doesn't exist."""
    p = _path()
    if not p.exists():
        return []
    data = json.loads(p.read_text())
    return [WishlistBook(title=b["title"], author=b["author"]) for b in data]


def save(books: list[WishlistBook]) -> None:
    """Write books to the local wishlist file."""
    p = _path()
    p.write_text(
        json.dumps([{"title": b.title, "author": b.author} for b in books], indent=2) + "\n"
    )


def add(title: str, author: str) -> WishlistBook:
    """Add a book to the local wishlist. Returns the added book."""
    books = load()
    book = WishlistBook(title=title, author=author)
    books.append(book)
    save(books)
    return book


def remove(title: str) -> WishlistBook | None:
    """Remove the first book whose title matches (case-insensitive). Returns it, or None."""
    books = load()
    needle = title.lower()
    match = next((b for b in books if b.title.lower() == needle), None)
    if match:
        save([b for b in books if b is not match])
    return match
