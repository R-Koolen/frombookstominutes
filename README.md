# frombookstominutes

Check which books on your Goodreads **to-read** shelf are available on **Storytel**.

The script reads your exported Goodreads CSV, searches each book on Storytel using a headless browser, and produces:

- `output/storytel_matches.csv` — machine-readable results (opens in Excel / Google Sheets)
- `output/report.html` — a color-coded, sortable, filterable HTML report with clickable Storytel links

You then open each "exact match" or "possible match" link and add the book to your Storytel library yourself.

---

## Requirements

- Python 3.9 or later
- A Goodreads account with a to-read shelf

---

## Installation

```bash
# 1. Clone or download this repository
git clone <your-repo-url>
cd frombookstominutes

# 2. (Recommended) Create a virtual environment
python -m venv .venv
# On Windows:
.venv\Scripts\activate
# On Mac/Linux:
source .venv/bin/activate

# 3. Install Python dependencies
python -m pip install -r requirements.txt

# 4. Install the Playwright browser (Chromium)
python -m playwright install chromium
```

> **Windows note:** Always use `python -m pip` instead of plain `pip` to make sure packages install into the correct environment.

---

## Step 1 — Export your Goodreads library

1. Go to [goodreads.com](https://www.goodreads.com) and sign in.
2. Click **My Books** in the top navigation.
3. At the bottom of the left sidebar, click **Import and Export**.
4. Click **Export Library**.
5. Wait a moment — a download link will appear. Click it to download the CSV.
6. Rename the downloaded file to `goodreads_library_export.csv` and place it in this project folder (next to `main.py`).

> The file is added to `.gitignore` — it will **not** be committed to Git because it contains your personal reading history.

---

## Step 2 — Configure (optional)

Open `config.py` and adjust any settings:

| Setting | Default | What it does |
|---|---|---|
| `STORYTEL_MARKET` | `"nl"` | Storytel market to search — `"en"`, `"se"`, `"dk"`, etc. |
| `STORYTEL_FORMATS` | `"abook"` | Content types: `"abook"` (audiobooks), `"ebook"` (ebooks), `"abook%2Cebook"` (both) |
| `PREFERRED_LANGUAGE` | `"nl"` | Language searched first — `"nl"` Dutch, `"en"` English, `""` any |
| `FALLBACK_LANGUAGES` | `[]` | Languages tried in order if preferred finds nothing, e.g. `["en"]` |
| `ENABLE_TRANSLATION` | `True` | Translate Goodreads titles to match Dutch Storytel slugs (uses Google Translate, no API key needed) |
| `TRANSLATION_SOURCE_LANGUAGE` | `"en"` | Assumed language of your Goodreads titles |
| `REQUEST_DELAY_SECONDS` | `2.0` | Seconds to pause between searches — do not set below `1.0` |
| `MAX_RESULTS_TO_CHECK` | `20` | How many Storytel results to evaluate per book |
| `EXACT_MATCH_TITLE_THRESHOLD` | `85` | Title similarity (0–100) required for "exact match" |
| `EXACT_MATCH_AUTHOR_THRESHOLD` | `70` | Author similarity required for "exact match" |
| `POSSIBLE_MATCH_TITLE_THRESHOLD` | `45` | Title similarity floor for "possible match" (low = prefer false positives over false negatives) |

---

## Step 3 — Run

```bash
python main.py
```

Press **Ctrl+C** at any time to stop early — partial results will still be saved.

You will see progress in the terminal, for example:

```
10:42:01 [INFO] =======================================================
10:42:01 [INFO]   frombookstominutes — Goodreads → Storytel checker
10:42:01 [INFO] =======================================================
10:42:01 [INFO] Reading Goodreads export: goodreads_library_export.csv
10:42:01 [INFO] Found 47 book(s) on your to-read shelf.
10:42:01 [INFO] Searching Storytel /nl/ [audiobooks only] [language=nl]
10:42:03 [INFO] [1/47] 'Dune' by 'Herbert, Frank'
10:42:03 [INFO]           Searching Storytel for author: 'Herbert, Frank' ...
10:42:04 [INFO]           Found 5 candidate(s):
10:42:04 [INFO]             • 'Dune'
10:42:04 [INFO]             • 'Duine'
10:42:04 [INFO]   translate(en→nl): 'dune' → 'duin'
10:42:04 [INFO]   translate(nl→en): 'Dune' → 'Dune'
10:42:04 [INFO]           → EXACT MATCH | title: 100%  author: 0% | Storytel: 'Dune'
...
10:46:14 [INFO] Results: 29 exact  |  8 possible  |  10 not found  |  0 unavailable
10:46:14 [INFO] Report: output/report.html
```

---

## Step 4 — Open the report

Open `output/report.html` in any web browser (double-click the file).

**Filter by status** using the buttons at the top — click any chip to show only that category, click "show all" to reset.

**Sort** by clicking any column header.

| Color | Status | Meaning |
|---|---|---|
| 🟢 Green | **exact match** | High confidence — title matches well |
| 🟡 Yellow | **possible match** | Partial match — check the Storytel link to confirm |
| 🔴 Red | **not found** | No good match found on Storytel |
| ⚫ Gray | **search unavailable** | Playwright not installed or search timed out |

Click **Open on Storytel** in the Link column to open the matched book page. If it looks right, add it to your Storytel library manually.

---

## Troubleshooting

**"Could not find 'goodreads_library_export.csv'"**  
Make sure the file is in the same folder as `main.py` and the name matches exactly.

**All books show "search_unavailable"**  
Playwright is not installed. Run:
```bash
python -m pip install playwright
python -m playwright install chromium
```

**`translate failed` warnings in the terminal**  
`deep-translator` is missing or Google Translate is temporarily unreachable. Run:
```bash
python -m pip install deep-translator
```
The tool still works without translation, but Dutch-translated book titles may score lower.

**Results look wrong / no books found**  
Storytel may have updated their page structure. Open `config.py` and update `STORYTEL_RESULT_CARD_SELECTOR`. Use Chrome DevTools on `https://www.storytel.com/nl/search/all?query=dune` to find the correct selector for book result cards.

**CAPTCHA or blocked requests**  
Increase `REQUEST_DELAY_SECONDS` in `config.py`. If Storytel returns CAPTCHAs, wait a while before running the script again.

---

## Ethics and Legal Notice

- This tool reads **your own data** that you exported from your own Goodreads account.
- It searches Storytel's **publicly visible search page** — the same results anyone sees in a browser. It does not bypass authentication, access paid content, or circumvent any technical protection.
- Storytel's `robots.txt` permits general crawling (it only blocks sign-up URLs with consumable parameters).
- The default delay of 2 seconds between requests is intentional. **Do not set it below 1 second.** The goal is personal use, not bulk data collection.
- **This tool is for personal use only.** Do not use it commercially, redistribute Storytel's data, or run it on behalf of others.
- If Storytel contacts you and asks you to stop using this tool, please stop.
