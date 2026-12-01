"""Shared helpers for deriving counts from README.md.

README.md is the single source of truth for how many apps and categories exist.
Everything else (docs, SVG assets, tests) derives its numbers from here.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README_PATH = ROOT / "README.md"

APP_ENTRY = re.compile(r"^- \*\*\[([^\]]+)\]\([^)]+\)\*\*:", re.MULTILINE)
EXCLUDED_HEADINGS = {"Contents", "Contributing", "License"}


def categories_and_entries(readme_text):
    """Return (categories, {category: [app names]}) parsed from README markdown."""
    categories = []
    entries = {}
    current_category = None

    for line in readme_text.splitlines():
        heading = re.match(r"^## (.+)$", line)
        if heading:
            current_category = heading.group(1)
            if current_category not in EXCLUDED_HEADINGS:
                categories.append(current_category)
                entries[current_category] = []
            continue

        if current_category in entries:
            app = APP_ENTRY.match(line)
            if app:
                entries[current_category].append(app.group(1))

    return categories, entries


def readme_text():
    return README_PATH.read_text(encoding="utf-8")


def counts(text=None):
    """Return (app_count, category_count) derived from README.md."""
    if text is None:
        text = readme_text()
    categories, entries = categories_and_entries(text)
    return sum(len(names) for names in entries.values()), len(categories)
