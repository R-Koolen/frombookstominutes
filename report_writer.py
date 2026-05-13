import logging
import os

import pandas as pd
from jinja2 import Environment, FileSystemLoader

from config import TEMPLATE_DIR, TEMPLATE_FILE

logger = logging.getLogger(__name__)


def save_csv(results: list[dict], filepath: str) -> None:
    """Save the results list to a CSV file."""
    df = pd.DataFrame(results)
    df.to_csv(filepath, index=False, encoding="utf-8-sig")  # utf-8-sig for Excel compatibility
    logger.info(f"CSV saved → {filepath}")


def generate_html_report(results: list[dict], filepath: str) -> None:
    """Render the Jinja2 HTML template and write the report file."""
    env = Environment(
        loader=FileSystemLoader(TEMPLATE_DIR),
        autoescape=True,
    )
    template = env.get_template(TEMPLATE_FILE)

    counts = _count_statuses(results)
    html = template.render(results=results, counts=counts)

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(html)
    logger.info(f"HTML report saved → {filepath}")


def _count_statuses(results: list[dict]) -> dict:
    counts = {"exact_match": 0, "possible_match": 0, "no_match": 0, "search_unavailable": 0}
    for r in results:
        status = r.get("match_status", "no_match")
        if status in counts:
            counts[status] += 1
        else:
            counts["no_match"] += 1
    counts["total"] = len(results)
    return counts
