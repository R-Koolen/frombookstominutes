import logging
import re

from thefuzz import fuzz

from config import (
    ENABLE_TRANSLATION,
    EXACT_MATCH_AUTHOR_THRESHOLD,
    EXACT_MATCH_TITLE_THRESHOLD,
    POSSIBLE_MATCH_TITLE_THRESHOLD,
    PREFERRED_LANGUAGE,
    TRANSLATION_SOURCE_LANGUAGE,
)

logger = logging.getLogger(__name__)

# Caches translated titles so each unique title is only translated once per run.
_translation_cache: dict[str, str] = {}
_back_translation_cache: dict[str, str] = {}


def normalize_author(name: str) -> str:
    """Convert "Last, First" to "First Last" for consistent fuzzy comparison."""
    if not name:
        return ""
    parts = [p.strip() for p in name.split(",")]
    if len(parts) == 2:
        return f"{parts[1]} {parts[0]}"
    return name


def _translate_title(title: str) -> str:
    """
    Translate title from TRANSLATION_SOURCE_LANGUAGE to PREFERRED_LANGUAGE.
    Returns the original title on any error (network, rate limit, etc.).
    """
    if not ENABLE_TRANSLATION or not PREFERRED_LANGUAGE:
        return title
    if not title or PREFERRED_LANGUAGE == TRANSLATION_SOURCE_LANGUAGE:
        return title
    if title in _translation_cache:
        return _translation_cache[title]
    try:
        from deep_translator import GoogleTranslator
        translated = GoogleTranslator(
            source=TRANSLATION_SOURCE_LANGUAGE,
            target=PREFERRED_LANGUAGE,
        ).translate(title)
        _translation_cache[title] = translated or title
        logger.info(
            f"  translate({TRANSLATION_SOURCE_LANGUAGE}→{PREFERRED_LANGUAGE}): "
            f"{title!r} → {_translation_cache[title]!r}"
        )
    except Exception as exc:
        logger.warning(f"  translate failed for {title!r}: {exc}")
        _translation_cache[title] = title
    return _translation_cache[title]


def _back_translate_title(title: str) -> str:
    """
    Translate a Storytel candidate title from PREFERRED_LANGUAGE back to
    TRANSLATION_SOURCE_LANGUAGE for comparison with the English Goodreads title.
    Returns the original title on any error.
    """
    if not ENABLE_TRANSLATION or not PREFERRED_LANGUAGE:
        return title
    if not title or PREFERRED_LANGUAGE == TRANSLATION_SOURCE_LANGUAGE:
        return title
    if title in _back_translation_cache:
        return _back_translation_cache[title]
    try:
        from deep_translator import GoogleTranslator
        back = GoogleTranslator(
            source=PREFERRED_LANGUAGE,
            target=TRANSLATION_SOURCE_LANGUAGE,
        ).translate(title)
        _back_translation_cache[title] = back or title
        logger.info(
            f"  translate({PREFERRED_LANGUAGE}→{TRANSLATION_SOURCE_LANGUAGE}): "
            f"{title!r} → {_back_translation_cache[title]!r}"
        )
    except Exception as exc:
        logger.warning(f"  back-translate failed for {title!r}: {exc}")
        _back_translation_cache[title] = title
    return _back_translation_cache[title]


_ARTICLES = {"the", "a", "an", "de", "het", "een"}


def _extract_title_keyword(title: str) -> str:
    """
    Strip subtitle (after :, -, —, –) and leading articles to get the
    distinctive part of a title.
    "The Silk Roads: A New History of the World" → "silk roads"
    "Dune"                                        → "dune"
    """
    head = re.split(r"[:\-—–]", title, maxsplit=1)[0].strip()
    words = head.lower().split()
    while words and words[0] in _ARTICLES:
        words.pop(0)
    return " ".join(words)


def _keyword_substring_score(gr_title: str, st_title: str) -> int:
    """
    If the translated English keyword (e.g. 'silk roads' → 'zijderoutes')
    appears as a substring inside the Storytel candidate title, return 90.
    Also checks the original English keyword in case Storytel kept it in English.
    """
    keyword_en = _extract_title_keyword(gr_title)
    if not keyword_en:
        return 0
    st_lower = st_title.lower()
    if keyword_en in st_lower:
        return 90
    keyword_translated = _translate_title(keyword_en)
    if keyword_translated and keyword_translated.lower() in st_lower:
        return 90
    return 0


def _best_title_score(gr_title: str, st_title: str) -> int:
    """
    Compute many similarity signals between the Goodreads title and a
    Storytel candidate title; return the highest score.
    Prefers false positives over false negatives.
    """
    gr = gr_title.lower()
    st = st_title.lower()

    forward = _translate_title(gr_title).lower()       # English → Dutch
    back    = _back_translate_title(st_title).lower()  # Dutch   → English

    return max(
        # Direct (English vs Dutch)
        fuzz.token_set_ratio(gr, st),
        fuzz.partial_ratio(gr, st),

        # Forward-translated (Dutch vs Dutch)
        fuzz.token_set_ratio(forward, st),
        fuzz.partial_ratio(forward, st),
        fuzz.token_sort_ratio(forward, st),

        # Back-translated (English vs English) — usually the strongest signal
        fuzz.token_set_ratio(gr, back),
        fuzz.partial_ratio(gr, back),
        fuzz.token_sort_ratio(gr, back),

        # Keyword substring (the discriminator)
        _keyword_substring_score(gr_title, st_title),
    )


def compute_similarity(
    gr_title: str,
    gr_author: str,
    st_title: str,
    st_author: str,
) -> dict:
    """Return title and author similarity scores (0–100)."""
    title_sim = _best_title_score(gr_title, st_title)
    author_sim = fuzz.token_sort_ratio(
        normalize_author(gr_author).lower(),
        normalize_author(st_author).lower(),
    )
    return {"title_similarity": title_sim, "author_similarity": author_sim}


def determine_match_status(
    title_sim: int,
    author_sim: int,
    isbn_match: bool,
) -> str:
    """Return 'exact_match', 'possible_match', or 'no_match'."""
    if title_sim == 100:
        return "exact_match"
    if title_sim >= EXACT_MATCH_TITLE_THRESHOLD and author_sim >= EXACT_MATCH_AUTHOR_THRESHOLD:
        return "exact_match"
    if title_sim >= POSSIBLE_MATCH_TITLE_THRESHOLD or isbn_match:
        return "possible_match"
    return "no_match"


def find_best_match(goodreads_book: dict, candidates: list[dict]) -> dict:
    """Score every candidate and return the best-matching result dict."""
    gr_title = goodreads_book.get("title", "")
    gr_author = goodreads_book.get("author", "")
    gr_isbn = goodreads_book.get("isbn", "") or goodreads_book.get("isbn13", "")

    if not candidates:
        return _build_result(goodreads_book, {}, 0, 0, "no_match")

    best_score = -1
    best_candidate = None
    best_sims = {"title_similarity": 0, "author_similarity": 0}

    for candidate in candidates:
        sims = compute_similarity(
            gr_title,
            gr_author,
            candidate.get("storytel_title", ""),
            candidate.get("storytel_author", ""),
        )
        combined = sims["title_similarity"] * 0.6 + sims["author_similarity"] * 0.4
        if combined > best_score:
            best_score = combined
            best_candidate = candidate
            best_sims = sims

    isbn_match = bool(gr_isbn and gr_isbn == best_candidate.get("storytel_isbn", ""))
    status = determine_match_status(
        best_sims["title_similarity"],
        best_sims["author_similarity"],
        isbn_match,
    )

    return _build_result(
        goodreads_book,
        best_candidate,
        best_sims["title_similarity"],
        best_sims["author_similarity"],
        status,
    )


def _build_result(
    goodreads_book: dict,
    candidate: dict,
    title_sim: int,
    author_sim: int,
    status: str,
) -> dict:
    return {
        "goodreads_title": goodreads_book.get("title", ""),
        "goodreads_author": goodreads_book.get("author", ""),
        "goodreads_isbn": goodreads_book.get("isbn", "") or goodreads_book.get("isbn13", ""),
        "storytel_title": candidate.get("storytel_title", "") if candidate else "",
        "storytel_author": candidate.get("storytel_author", "") if candidate else "",
        "title_similarity": title_sim,
        "author_similarity": author_sim,
        "match_status": status,
        "storytel_url": candidate.get("storytel_url", "") if candidate else "",
    }
