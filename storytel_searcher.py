import logging
import urllib.parse

from config import (
    MAX_RESULTS_TO_CHECK,
    PREFERRED_LANGUAGE,
    SEARCH_TIMEOUT_SECONDS,
    STORYTEL_BASE_URL,
    STORYTEL_FORMATS,
    STORYTEL_MARKET,
    STORYTEL_RESULT_CARD_SELECTOR,
)

logger = logging.getLogger(__name__)

try:
    from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    logger.warning(
        "Playwright is not installed. Install it with:\n"
        "  pip install playwright\n"
        "  python -m playwright install chromium\n"
        "All books will be marked as 'search_unavailable'."
    )


class StorytelSearcher:
    """
    Search Storytel using a headless Chromium browser (required because
    Storytel's search results page is JavaScript-rendered).

    Usage:
        with StorytelSearcher() as searcher:
            results = searcher.search("Dune", "Frank Herbert")
    """

    def __init__(self):
        self._playwright = None
        self._browser = None
        self._page = None

    def __enter__(self) -> "StorytelSearcher":
        if not PLAYWRIGHT_AVAILABLE:
            return self
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch(headless=True)
        context = self._browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        )
        self._page = context.new_page()
        logger.debug("Playwright browser started.")
        return self

    def __exit__(self, *args):
        if self._browser:
            self._browser.close()
        if self._playwright:
            self._playwright.stop()
        logger.debug("Playwright browser closed.")

    def search(self, title: str, author: str, isbn: str = "") -> list[dict]:
        """
        Search Storytel once per book using title + author.
        Applies PREFERRED_LANGUAGE as a language filter when set.
        Returns [] if Playwright is unavailable or the search fails.
        """
        if not PLAYWRIGHT_AVAILABLE or self._page is None:
            return []

        return self._search_single_query(f"{title} {author}", language=PREFERRED_LANGUAGE)

    def _search_single_query(self, query_str: str, language: str = "") -> list[dict]:
        """Navigate to one search URL, wait for results, return parsed candidates."""
        url = self._build_url(query_str, language)
        label = f"{query_str!r}" + (f" [lang={language}]" if language else "")
        logger.debug(f"Fetching: {url}")

        try:
            self._page.goto(url, wait_until="domcontentloaded", timeout=SEARCH_TIMEOUT_SECONDS * 1000)
            self._page.wait_for_selector(
                STORYTEL_RESULT_CARD_SELECTOR,
                timeout=SEARCH_TIMEOUT_SECONDS * 1000,
            )
        except PlaywrightTimeout:
            logger.warning(
                f"Timed out waiting for search results for {label}. "
                "This may be a network issue or a CAPTCHA — the script will continue."
            )
            return []
        except Exception as exc:
            logger.warning(f"Unexpected error while searching {label}: {exc}")
            return []

        candidates = self._parse_search_results()

        if not candidates:
            logger.debug(
                f"No results for {label}. "
                "If unexpected, Storytel's page structure may have changed — "
                "update STORYTEL_RESULT_CARD_SELECTOR in config.py."
            )

        return candidates

    def _build_url(self, query_str: str, language: str = "") -> str:
        # STORYTEL_FORMATS is already URL-encoded (e.g. "abook%2Cebook"), so
        # we build the query string manually to avoid double-encoding the comma.
        url = (
            f"{STORYTEL_BASE_URL}/{STORYTEL_MARKET}/search/all"
            f"?query={urllib.parse.quote_plus(query_str)}"
            f"&formats={STORYTEL_FORMATS}"
        )
        if language:
            url += f"&languages={urllib.parse.quote_plus(language)}"
        return url

    def _parse_search_results(self) -> list[dict]:
        """Extract book cards from the rendered search results page."""
        results = []
        seen_urls = set()

        try:
            links = self._page.query_selector_all(STORYTEL_RESULT_CARD_SELECTOR)
        except Exception as exc:
            logger.warning(f"Could not query search result elements: {exc}")
            return []

        for link in links:
            if len(results) >= MAX_RESULTS_TO_CHECK:
                break
            try:
                candidate = self._extract_card(link)
            except Exception as exc:
                logger.debug(f"Skipping a card due to extraction error: {exc}")
                continue

            if not candidate or not candidate.get("storytel_url"):
                continue
            if candidate["storytel_url"] in seen_urls:
                continue
            seen_urls.add(candidate["storytel_url"])
            results.append(candidate)

        return results

    def _extract_card(self, link_element) -> dict | None:
        """Pull title and URL from a single book-link element."""
        href = link_element.get_attribute("href") or ""
        if not href or "/books/" not in href:
            return None

        url = href if href.startswith("http") else STORYTEL_BASE_URL + href

        # Title always derived from the URL slug — DOM text extraction is
        # unreliable on Storytel's JS-rendered pages.
        title = _title_from_url_slug(href)

        # Author still attempted from DOM; empty string is fine if not found.
        author = _text_from_child(
            link_element,
            "[class*='author'], [class*='Author'], p, small",
        )

        return {
            "storytel_title": title,
            "storytel_author": author.strip(),
            "storytel_url": url,
            "storytel_isbn": "",
        }


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _text_from_child(element, selector: str) -> str:
    """Return stripped inner text of the first matching child, or ''."""
    try:
        child = element.query_selector(selector)
        if child:
            return (child.inner_text() or "").strip()
    except Exception:
        pass
    return ""


def _title_from_url_slug(href: str) -> str:
    """
    Derive a clean title from the Storytel URL slug.
    e.g. '/nl/books/china-in-ten-words-201961' → 'China In Ten Words'
    """
    try:
        slug = href.rstrip("/").split("/")[-1]
        parts = slug.rsplit("-", 1)
        if len(parts) == 2 and parts[1].isdigit():
            return parts[0].replace("-", " ").title()
        return slug.replace("-", " ").title()
    except Exception:
        return ""
