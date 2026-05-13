# frombookstominutes

Check which books on your Goodreads **to-read** shelf are available on **Storytel**.

The script reads your exported Goodreads CSV, searches each book on Storytel using a headless browser, fuzzy-matches the results, and produces:

- `output/storytel_matches.csv` — machine-readable results (opens in Excel / Google Sheets)
- `output/report.html` — a color-coded, sortable HTML report with clickable Storytel links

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
pip install -r requirements.txt

# 4. Install the Playwright browser (Chromium)
python -m playwright install chromium
```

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
| `STORYTEL_MARKET` | `"nl"` | Change to `"en"`, `"se"`, `"dk"`, etc. for other Storytel markets |
| `PREFERRED_LANGUAGE` | `"nl"` | Your preferred audiobook language (`"nl"` = Dutch, `"en"` = English, `""` = any). Shown in logs. |
| `ENABLE_TITLE_ONLY_FALLBACK` | `True` | After the primary title+author search, also run a title-only search. Fixes misses caused by author name differences (e.g. "Yu Hua") and helps surface Dutch translations of English-titled books. |
| `REQUEST_DELAY_SECONDS` | `2.0` | Seconds to pause between searches — do not set below `1.0` |
| `EXACT_MATCH_TITLE_THRESHOLD` | `85` | Title similarity score (0–100) required for an "exact match" |
| `EXACT_MATCH_AUTHOR_THRESHOLD` | `70` | Author similarity score required for an "exact match" |
| `POSSIBLE_MATCH_TITLE_THRESHOLD` | `60` | Title similarity floor for a "possible match" |
| `MAX_RESULTS_TO_CHECK` | `5` | How many Storytel results to evaluate per book |

---

## Step 3 — Run

```bash
python main.py
```

You will see progress in your terminal, for example:

```
10:42:01 [INFO] Reading: goodreads_library_export.csv
10:42:01 [INFO] Found 47 book(s) on your to-read shelf
10:42:03 [INFO] [1/47] Searching: 'Dune' by 'Herbert, Frank'
10:42:05 [INFO]          → exact_match (title: 100%,  author: 92%)
10:42:07 [INFO] [2/47] Searching: 'The Name of the Wind' by 'Rothfuss, Patrick'
...
10:46:14 [INFO] Done. 29 exact match(es), 8 possible, 10 not found, 0 unavailable.
10:46:14 [INFO] Open your report: output/report.html
```

---

## Step 4 — Open the report

Open `output/report.html` in any web browser (double-click the file). You will see a table like this:

| Color | Status | Meaning |
|---|---|---|
| 🟢 Green | **exact match** | High confidence — title and author both match well |
| 🟡 Yellow | **possible match** | Partial match — check the Storytel link to confirm |
| 🔴 Red | **not found** | Storytel search returned no good match |
| ⚫ Gray | **search unavailable** | Playwright is not installed or search timed out |

Click **Open on Storytel** in the Link column to open the matched book page. If it looks right, add it to your Storytel library manually.

Click any column header to sort the table.

---

## Troubleshooting

**"Could not find 'goodreads_library_export.csv'"**  
Make sure the file is in the same folder as `main.py` and the name matches exactly.

**All books show "search_unavailable"**  
Playwright is not installed. Run:
```bash
pip install playwright
python -m playwright install chromium
```

**Results look wrong / no books found**  
Storytel may have updated their page structure. Open `config.py` and update `STORYTEL_RESULT_CARD_SELECTOR`. Use Chrome DevTools on `https://www.storytel.com/nl/search?q=dune` to find the correct selector.

**CAPTCHA or blocked requests**  
Increase `REQUEST_DELAY_SECONDS` in `config.py`. If Storytel starts returning CAPTCHAs, wait a while before running the script again.

---

## Ethics and Legal Notice

- This tool reads **your own data** that you exported from your own Goodreads account.
- It searches Storytel's **publicly visible search page** — the same results anyone can see in a browser. It does not bypass authentication, access paid content, or circumvent any technical protection.
- Storytel's `robots.txt` permits general crawling (it only blocks sign-up URLs with consumable parameters).
- The default delay of 2 seconds between requests is intentional. **Do not set it below 1 second.** The goal is personal use, not bulk data collection.
- **This tool is for personal use only.** Do not use it commercially, redistribute Storytel's data, or run it on behalf of others.
- If Storytel contacts you and asks you to stop using this tool, please stop.
