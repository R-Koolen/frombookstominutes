import logging
import re

import pandas as pd

logger = logging.getLogger(__name__)


def load_goodreads_csv(filepath: str) -> pd.DataFrame:
    """Read the Goodreads export CSV and return a raw DataFrame."""
    try:
        df = pd.read_csv(filepath, on_bad_lines="skip")
    except FileNotFoundError:
        raise FileNotFoundError(
            f"Could not find '{filepath}'.\n"
            "Export your Goodreads library first:\n"
            "  Goodreads.com → My Books → Import and Export → Export Library\n"
            f"Then save the downloaded file as '{filepath}' in this folder."
        )
    logger.debug(f"Loaded {len(df)} rows from {filepath}")
    return df


def filter_to_read(df: pd.DataFrame) -> list[dict]:
    """Return books on the 'to-read' shelf as a list of dicts."""
    if "Exclusive Shelf" not in df.columns:
        raise ValueError(
            "Column 'Exclusive Shelf' not found in the CSV. "
            "Make sure you are using a Goodreads library export file."
        )

    mask = df["Exclusive Shelf"].str.strip().str.lower() == "to-read"
    filtered = df[mask].copy()
    logger.info(f"Total rows: {len(df)} — To-read shelf: {len(filtered)}")

    books = []
    for _, row in filtered.iterrows():
        books.append({
            "title": _safe_str(row.get("Title")),
            "author": _safe_str(row.get("Author")),
            "isbn": clean_isbn(row.get("ISBN")),
            "isbn13": clean_isbn(row.get("ISBN13")),
        })
    return books


def clean_isbn(value) -> str:
    """Strip Goodreads' Excel-safe ISBN format: =\"0553293354\" → 0553293354."""
    if pd.isna(value):
        return ""
    raw = str(value).strip()
    # Remove leading =, surrounding quotes, and whitespace
    cleaned = re.sub(r'^=?"?|"?$', "", raw).strip()
    return cleaned if cleaned else ""


def _safe_str(value) -> str:
    """Return a clean string, or empty string if the value is NaN/None."""
    if pd.isna(value):
        return ""
    return str(value).strip()
