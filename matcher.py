from thefuzz import fuzz

from config import (
    EXACT_MATCH_AUTHOR_THRESHOLD,
    EXACT_MATCH_TITLE_THRESHOLD,
    POSSIBLE_MATCH_TITLE_THRESHOLD,
)


def normalize_author(name: str) -> str:
    """
    Convert "Last, First" to "First Last" so fuzzy comparison works correctly
    when Goodreads and Storytel use different name formats.
    """
    if not name:
        return ""
    parts = [p.strip() for p in name.split(",")]
    if len(parts) == 2:
        return f"{parts[1]} {parts[0]}"
    return name


def compute_similarity(
    gr_title: str,
    gr_author: str,
    st_title: str,
    st_author: str,
) -> dict:
    """
    Return title and author similarity scores (0–100).
    Title comes from the URL slug so token_sort_ratio gives reliable results.
    """
    title_sim = fuzz.token_sort_ratio(gr_title.lower(), st_title.lower())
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
    # 100% title match from URL slug = book is definitely on Storytel
    if title_sim == 100:
        return "exact_match"
    if title_sim >= EXACT_MATCH_TITLE_THRESHOLD and author_sim >= EXACT_MATCH_AUTHOR_THRESHOLD:
        return "exact_match"
    if title_sim >= POSSIBLE_MATCH_TITLE_THRESHOLD or isbn_match:
        return "possible_match"
    return "no_match"


def find_best_match(goodreads_book: dict, candidates: list[dict]) -> dict:
    """
    Score every candidate against the Goodreads book and return the result
    dict for the best-scoring candidate, or a no_match placeholder if empty.
    """
    gr_title = goodreads_book.get("title", "")
    gr_author = goodreads_book.get("author", "")
    gr_isbn = goodreads_book.get("isbn", "") or goodreads_book.get("isbn13", "")

    if not candidates:
        return _build_result(goodreads_book, {}, 0, "no_match")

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

    return _build_result(goodreads_book, best_candidate, best_sims["author_similarity"], status)


def _build_result(
    goodreads_book: dict,
    candidate: dict,
    author_sim: int,
    status: str,
) -> dict:
    return {
        "goodreads_title": goodreads_book.get("title", ""),
        "goodreads_author": goodreads_book.get("author", ""),
        "goodreads_isbn": goodreads_book.get("isbn", "") or goodreads_book.get("isbn13", ""),
        "storytel_title": candidate.get("storytel_title", "") if candidate else "",
        "storytel_author": candidate.get("storytel_author", "") if candidate else "",
        "author_similarity": author_sim,
        "match_status": status,
        "storytel_url": candidate.get("storytel_url", "") if candidate else "",
    }
