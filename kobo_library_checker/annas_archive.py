"""Anna's Archive search integration."""

import logging
import os
import re
import time
from urllib.parse import quote_plus

import requests

from .models import AvailabilityStatus, LibraryResult, WishlistBook

logger = logging.getLogger(__name__)

# Built-in mirrors, tried in order when no env override is set.
DEFAULT_MIRRORS: list[str] = [
    "annas-archive.pk",
    "annas-archive.gd",
    "annas-archive.gl",
]

LIBRARY_NAME = "annas_archive"
REQUEST_DELAY = 0.5
USER_AGENT = "kobo-library-checker/1.0"

# Regex to extract (md5_path, title, author) from search result blocks.
# Each result block has two data-content attrs in order: title then author.
_RESULT_RE = re.compile(
    r'href="(/md5/[a-f0-9]+)"[^>]*>.*?' r'data-content="([^"]+)".*?' r'data-content="([^"]+)"',
    re.DOTALL,
)

STOP_WORDS = {"the", "a", "an", "of", "and", "in", "on", "at", "to", "for", "is", "by"}


def _significant_words(text: str) -> list[str]:
    return [w for w in text.lower().split() if len(w) > 2 and w not in STOP_WORDS]


def get_mirrors(extra: list[str] | None = None) -> list[str]:
    """
    Return the full ordered mirror list.

    Priority: extra (caller-supplied) → ANNAS_ARCHIVE_MIRRORS env var → built-ins.
    All three sources are concatenated so every mirror is tried.
    """
    env_mirrors = [
        m.strip() for m in os.getenv("ANNAS_ARCHIVE_MIRRORS", "").split(",") if m.strip()
    ]
    return (extra or []) + env_mirrors + DEFAULT_MIRRORS


class AnnasArchiveClient:
    """Scraper client for Anna's Archive with automatic mirror failover."""

    def __init__(self, extra_mirrors: list[str] | None = None) -> None:
        """
        Args:
            extra_mirrors: Additional mirror hostnames to try before the defaults.
                           Combined with ANNAS_ARCHIVE_MIRRORS env var and built-ins.
        """
        self._mirrors = get_mirrors(extra_mirrors)
        self._active_mirror: str | None = None  # last mirror known to work
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})
        self._last_request: float = 0

    def _rate_limit(self) -> None:
        elapsed = time.time() - self._last_request
        if elapsed < REQUEST_DELAY:
            time.sleep(REQUEST_DELAY - elapsed)
        self._last_request = time.time()

    def _get(self, path: str) -> tuple[requests.Response, str] | None:
        """
        Fetch path from the best available mirror.

        Tries the last known-good mirror first, then falls back through the
        full list. Returns (response, base_url) for the first success, or
        None if every mirror fails.
        """
        # Put the active mirror first so it's retried before the others.
        ordered = []
        if self._active_mirror:
            ordered.append(self._active_mirror)
        ordered.extend(m for m in self._mirrors if m != self._active_mirror)

        for mirror in ordered:
            url = f"https://{mirror}{path}"
            try:
                self._rate_limit()
                response = self.session.get(url, timeout=20)
                response.raise_for_status()
                self._active_mirror = mirror
                return response, f"https://{mirror}"
            except requests.RequestException as e:
                logger.debug(f"Mirror {mirror} failed: {e}")
                if mirror == self._active_mirror:
                    self._active_mirror = None  # force re-probe on next call

        return None

    def search(self, book: WishlistBook) -> LibraryResult:
        """Search for a book, preferring epub; falls back to any format."""
        query = quote_plus(book.search_query())

        for ext_param in ("&ext=epub", ""):
            result = self._get(f"/search?q={query}{ext_param}")
            if result is None:
                return LibraryResult(
                    library_name=LIBRARY_NAME,
                    status=AvailabilityStatus.ERROR,
                    error_message="All mirrors unreachable",
                )

            response, base_url = result
            match = self._find_best_match(response.text, book)
            if match:
                md5_path, _title, _author = match
                return LibraryResult(
                    library_name=LIBRARY_NAME,
                    status=AvailabilityStatus.AVAILABLE,
                    url=f"{base_url}{md5_path}",
                )

        return LibraryResult(
            library_name=LIBRARY_NAME,
            status=AvailabilityStatus.NOT_FOUND,
        )

    def _find_best_match(self, html: str, book: WishlistBook) -> tuple[str, str, str] | None:
        """Return (md5_path, title, author) for the first acceptable match."""
        seen: set[str] = set()
        book_title_words = set(_significant_words(book.title))
        book_author_words = _significant_words(book.author)

        for m in _RESULT_RE.finditer(html):
            md5_path, title, author = m.group(1), m.group(2), m.group(3)
            if md5_path in seen:
                continue
            seen.add(md5_path)

            item_title_words = set(_significant_words(title))
            if not book_title_words or not item_title_words:
                continue

            common = book_title_words & item_title_words
            ratio = len(common) / len(book_title_words)
            title_contains = (
                book.title.lower() in title.lower() or title.lower() in book.title.lower()
            )

            if ratio < 0.7 and not title_contains:
                continue

            if not any(w in author.lower() for w in book_author_words):
                continue

            return (md5_path, title, author)

        return None


def search_annas_archive(book: WishlistBook) -> LibraryResult:
    """Search Anna's Archive for a single book."""
    return AnnasArchiveClient().search(book)
