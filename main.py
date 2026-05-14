"""
frombookstominutes — Check your Goodreads to-read list against Storytel.

Usage:
    python main.py

Place your Goodreads export CSV at:  goodreads_library_export.csv
Results will be written to:          output/storytel_matches.csv
                                     output/report.html

Press Ctrl+C at any time to stop early — partial results will still be saved.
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
    PREFERRED_LANGUAGE,
    REQUEST_DELAY_SECONDS,
    STORYTEL_FORMATS,
    STORYTEL_MARKET,
)
from goodreads_reader import filter_to_read, load_goodreads_csv
from matcher import find_best_match
from report_writer import generate_html_report, save_csv
from storytel_searcher import StorytelSearcher

_FORMAT_LABELS = {
    "abook%2Cebook": "audiobooks + ebooks",
    "abook": "audiobooks only",
    "ebook": "ebooks only",
}


def setup_logging() -> None:
    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL, logging.INFO),
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )


def _write_outputs(results: list[dict], logger: logging.Logger) -> None:
    """Save CSV and HTML report. Called both on normal finish and on Ctrl+C."""
    if not results:
        logger.warning("No results to save.")
        return
    logger.info(f"Saving {len(results)} result(s)...")
    save_csv(results, OUTPUT_CSV)
    generate_html_report(results, OUTPUT_HTML)


def main() -> None:
    setup_logging()
    logger = logging.getLogger(__name__)

    logger.info("=" * 55)
    logger.info("  frombookstominutes — Goodreads → Storytel checker")
    logger.info("=" * 55)

    # 1. Ensure output directory exists
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # 2. Load and filter Goodreads data
    logger.info(f"Reading Goodreads export: {GOODREADS_CSV}")
    df = load_goodreads_csv(GOODREADS_CSV)
    to_read_books = filter_to_read(df)
    total = len(to_read_books)

    if total == 0:
        logger.warning("No to-read books found. Check your CSV file.")
        return

    logger.info(f"Found {total} book(s) on your to-read shelf.")

    # 3. Show search configuration
    lang_label = f"language={PREFERRED_LANGUAGE}" if PREFERRED_LANGUAGE else "any language"
    fmt_label  = _FORMAT_LABELS.get(STORYTEL_FORMATS, STORYTEL_FORMATS)
    logger.info(
        f"Searching Storytel /{STORYTEL_MARKET}/ "
        f"[{fmt_label}] [{lang_label}]"
    )
    logger.info(f"Delay between searches: {REQUEST_DELAY_SECONDS}s")
    logger.info(f"Press Ctrl+C at any time to stop and save partial results.")
    logger.info("-" * 55)

    # 4. Search each book on Storytel
    results = []
    try:
        with StorytelSearcher() as searcher:
            logger.info("Browser started — beginning search...")
            for i, book in enumerate(to_read_books, start=1):
                logger.info(
                    f"[{i}/{total}] '{book['title']}' by {book['author']!r}"
                )
                logger.info(
                    f"          Searching Storytel for author: {book['author']!r} ..."
                )

                candidates = searcher.search(book["title"], book["author"], book.get("isbn", ""))

                if candidates:
                    logger.info(f"          Found {len(candidates)} candidate(s):")
                    for c in candidates:
                        logger.info(f"            • {c['storytel_title']!r}")
                else:
                    logger.info("          No candidates returned from Storytel.")

                result = find_best_match(book, candidates)
                results.append(result)

                status  = result["match_status"]
                t_sim   = result["title_similarity"]
                a_sim   = result["author_similarity"]
                st_title = result["storytel_title"] or "—"

                logger.info(
                    f"          → {status.upper().replace('_', ' ')} "
                    f"| title: {t_sim}%  author: {a_sim}% "
                    f"| Storytel: {st_title!r}"
                )

                # Rate-limit: pause between requests, skip after the last book
                if i < total:
                    logger.info(
                        f"          Waiting {REQUEST_DELAY_SECONDS}s before next search..."
                    )
                    time.sleep(REQUEST_DELAY_SECONDS)

    except KeyboardInterrupt:
        logger.warning("")
        logger.warning("Stopped early by user (Ctrl+C).")
        logger.warning(f"Processed {len(results)} of {total} book(s).")

    # 5. Write outputs (always runs, even after Ctrl+C)
    logger.info("-" * 55)
    _write_outputs(results, logger)

    # 6. Summary
    if results:
        exact    = sum(1 for r in results if r["match_status"] == "exact_match")
        possible = sum(1 for r in results if r["match_status"] == "possible_match")
        none     = sum(1 for r in results if r["match_status"] == "no_match")
        unavail  = sum(1 for r in results if r["match_status"] == "search_unavailable")

        logger.info(
            f"Results: {exact} exact  |  {possible} possible  |  "
            f"{none} not found  |  {unavail} unavailable"
        )
        logger.info(f"Report: {OUTPUT_HTML}")


if __name__ == "__main__":
    main()
