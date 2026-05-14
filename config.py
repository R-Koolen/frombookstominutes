# ---------------------------------------------------------------------------
# config.py — all tuneable settings in one place
# Edit this file to customise behaviour before running main.py
# ---------------------------------------------------------------------------

# Storytel market / locale.
# Change to "en", "se", "dk", "de", etc. for other Storytel markets.
STORYTEL_MARKET = "nl"

STORYTEL_BASE_URL = "https://www.storytel.com"

# CSS selector that identifies individual book cards on the search results page.
# If Storytel updates their page structure and the script stops finding results,
# open https://www.storytel.com/nl/search/all?query=dune in Chrome DevTools,
# inspect a book card, and update this selector to match the new element.
STORYTEL_RESULT_CARD_SELECTOR = "a[href*='/books/']"

# Content formats to include in search results.
# Use exactly one of these values:
#   "abook%2Cebook"  — audiobooks AND ebooks  (%2C is a URL-encoded comma)
#   "abook"          — audiobooks only
#   "ebook"          — ebooks only
STORYTEL_FORMATS = "abook"

# ---------------------------------------------------------------------------
# Language search order
# ---------------------------------------------------------------------------

# Preferred language — searched first.
# If a 100%-title match is found in this language, the fallback list is skipped.
# Common codes: "nl" (Dutch), "en" (English), "de" (German), "fr" (French)
PREFERRED_LANGUAGE = "nl"

# Fallback languages — tried in order after the preferred language.
# Only these specific languages are attempted; there is no open-ended fallback.
#   ["en"]       — try English if Dutch search finds nothing
#   ["en", "de"] — try English, then German
#   []           — only ever search the preferred language
FALLBACK_LANGUAGES = []

# ---------------------------------------------------------------------------
# Title translation
# ---------------------------------------------------------------------------

# When True, Goodreads titles are translated to PREFERRED_LANGUAGE before
# comparison with Storytel results. This allows matching Dutch slugs like
# "china-in-tien-woorden" against the English title "China in Ten Words".
# Uses Google Translate — requires internet access, no API key needed.
ENABLE_TRANSLATION = True

# Assumed language of your Goodreads titles (the translation source).
TRANSLATION_SOURCE_LANGUAGE = "en"

# ---------------------------------------------------------------------------
# Search behaviour
# ---------------------------------------------------------------------------

# Seconds to wait between Storytel searches (between books, not between passes).
# Do not set below 1.0 — be polite to Storytel's servers.
REQUEST_DELAY_SECONDS = 2.0

# How many search result cards to evaluate per query pass.
MAX_RESULTS_TO_CHECK = 20

# Timeout (seconds) for Playwright to wait for search results to appear.
SEARCH_TIMEOUT_SECONDS = 12

# When True, each language pass also runs a title-only query in addition to
# title+author. This catches books where the author name is stored differently
# on Storytel (e.g. "Yu Hua") or where a translated title can be found by slug.
ENABLE_TITLE_ONLY_FALLBACK = True

# ---------------------------------------------------------------------------
# Fuzzy matching thresholds (0–100 scale).
# Increase to be more strict; decrease to catch more borderline matches.
# Note: a 100% title match (exact URL-slug match) is always an exact_match.
# ---------------------------------------------------------------------------
EXACT_MATCH_TITLE_THRESHOLD = 85   # title similarity required for "exact_match"
EXACT_MATCH_AUTHOR_THRESHOLD = 70  # author similarity required for "exact_match"
POSSIBLE_MATCH_TITLE_THRESHOLD = 45  # title similarity floor for "possible_match" (prefer false positive over false negative)

# ---------------------------------------------------------------------------
# File paths
# ---------------------------------------------------------------------------
GOODREADS_CSV = "goodreads_library_export.csv"

OUTPUT_DIR = "output"
OUTPUT_CSV = "output/storytel_matches.csv"
OUTPUT_HTML = "output/report.html"

TEMPLATE_DIR = "templates"
TEMPLATE_FILE = "report.html.j2"

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
LOG_LEVEL = "INFO"   # "DEBUG" for verbose output, "WARNING" to reduce noise
