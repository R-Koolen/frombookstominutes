"""
frombookstominutes — Check your Goodreads to-read list against Storytel.

Usage:
    python main.py

Place your Goodreads export CSV at:  goodreads_library_export.csv
Results will be written to:          output/storytel_matches.csv
                                     output/report.html
"""

import logging
import os
import time

from config import (
    GOODREADS_CSV,
    LOG_LEVEL,
    OUTPUT_CSV,
    OUTPUT_DIR,
    OUTPUT_HTML,
    REQUEST_DELAY_SECONDS,
)
from goodreads_reader import filter_to_read, load_goodreads_csv
from matcher import find_best_match
from report_writer import generate_html_report, save_csv
from storytel_searcher import StorytelSearcher


def setup_logging() -> None:
    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL, logging.INFO),
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )


def main() -> None:
    setup_logging()
    logger = logging.getLogger(__name__)

    # 1. Ensure output directory exists
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # 2. Load and filter Goodreads data
    logger.info(f"Reading: {GOODREADS_CSV}")
    df = load_goodreads_csv(GOODREADS_CSV)
    to_read_books = filter_to_read(df)
    total = len(to_read_books)
    logger.info(f"Found {total} book(s) on your to-read shelf")

    if total == 0:
        logger.warning("Nothing to do — no to-read books found. Check your CSV.")
        return

    # 3. Search each book on Storytel
    results = []
    with StorytelSearcher() as searcher:
        for i, book in enumerate(to_read_books, start=1):
            logger.info(f"[{i}/{total}] Searching: {book['title']!r} by {book['author']!r}")

            candidates = searcher.search(book["title"], book["author"], book.get("isbn", ""))
            result = find_best_match(book, candidates)
            results.append(result)

            logger.info(
                f"         → {result['match_status']} "
                f"(author: {result['author_similarity']}%)"
            )

            # Rate-limit: pause between requests, but not after the very last one
            if i < total:
                time.sleep(REQUEST_DELAY_SECONDS)

    # 4. Write outputs
    save_csv(results, OUTPUT_CSV)
    generate_html_report(results, OUTPUT_HTML)

    # 5. Print a human-readable summary
    exact    = sum(1 for r in results if r["match_status"] == "exact_match")
    possible = sum(1 for r in results if r["match_status"] == "possible_match")
    none     = sum(1 for r in results if r["match_status"] == "no_match")
    unavail  = sum(1 for r in results if r["match_status"] == "search_unavailable")

    logger.info(
        f"Done. {exact} exact match(es), {possible} possible, "
        f"{none} not found, {unavail} unavailable."
    )
    logger.info(f"Open your report: {OUTPUT_HTML}")


if __name__ == "__main__":
    main()
