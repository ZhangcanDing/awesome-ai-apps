#!/usr/bin/env python3
"""Keep every displayed count and category chip in sync with README.md.

README.md is the single source of truth. This script recomputes the app/category
totals and rewrites them wherever they appear:

  - README.md summary line
  - CONTRIBUTING.md intro
  - assets/logo.svg badge
  - assets/social-preview.svg stats and category chips
  - .github/PULL_REQUEST_TEMPLATE.md category list

Usage:
  python -m scripts.sync_counts          # update files in place
  python -m scripts.sync_counts --check  # exit 1 if anything is out of date
"""

import argparse
import html
import re
from pathlib import Path

from scripts.readme_stats import categories_and_entries, counts, readme_text

ROOT = Path(__file__).resolve().parents[1]

FONT = "'Segoe UI', system-ui, -apple-system, 'Helvetica Neue', Arial, sans-serif"
PALETTE = [
    "#22D3EE", "#A78BFA", "#34D399", "#F472B6", "#FB923C",
    "#F87171", "#60A5FA", "#FACC15", "#2DD4BF", "#E879F9",
]

# Short labels keep the chips compact; anything else falls back to the README
# name with "AI " stripped and a length cap.
SHORT_LABELS = {
    "AI Chatbots": "AI Chatbots",
    "AI Coding": "AI Coding",
    "AI Search & Research": "Search & Research",
    "AI Search Visibility": "Search Visibility",
    "AI Writing": "AI Writing",
    "AI Image": "AI Image",
    "AI Video": "AI Video",
    "AI Audio & Voice": "Audio & Voice",
    "AI Productivity & Knowledge": "Productivity",
    "AI Automation & Agents": "AI Agents",
    "Local & Open Source": "Open Source",
}


def short_label(name):
    label = SHORT_LABELS.get(name, name.removeprefix("AI "))
    if len(label) > 18:
        label = label[:17].rstrip() + "…"
    return label


def chip_block(category_names):
    """Render the social-preview category chips from the README headings."""
    total = len(category_names)
    columns = 6 if total > 10 else 5
    rows = -(-total // columns)  # ceil

    if rows <= 2:
        width, height, gap, top, font_size = 172, 50, 14, 452, 14
    elif rows == 3:
        width, height, gap, top, font_size = 172, 40, 8, 424, 13
    elif rows == 4:
        width, height, gap, top, font_size = 172, 32, 6, 420, 12
    else:
        raise SystemExit(
            f"Too many categories ({total}) to lay out in social-preview.svg"
        )

    step = width + (16 if columns == 6 else 24)
    lines = [f'  <g font-family="{FONT}">']

    for index, name in enumerate(category_names):
        row, column = divmod(index, columns)
        x = 80 + column * step
        y = top + row * (height + gap)
        center_y = y + height / 2
        baseline = round(center_y + font_size * 0.36)
        color = PALETTE[index % len(PALETTE)]
        label = html.escape(short_label(name), quote=False)

        lines.append(
            f'    <rect x="{x}" y="{y}" width="{width}" height="{height}" '
            f'rx="{height // 2}" fill="#FFFFFF" opacity="0.07" '
            f'stroke="#FFFFFF" stroke-opacity="0.14"/>'
        )
        lines.append(
            f'    <circle cx="{x + 20}" cy="{center_y:g}" r="5" fill="{color}"/>'
        )
        lines.append(
            f'    <text x="{x + 36}" y="{baseline}" font-size="{font_size}" '
            f'font-weight="600" fill="#E2E8F0">{label}</text>'
        )

    lines.append("  </g>")
    return "\n".join(lines)


def build_specs(apps, categories, category_names):
    """Return (path, pattern, replacement) triples for every derived value."""
    chips = chip_block(category_names)

    def replace_chips(match):
        return match.group(1) + chips + match.group(2)

    return [
        (
            ROOT / "README.md",
            re.compile(r"\*\*Total: \d+ AI apps across \d+ categories\*\*"),
            f"**Total: {apps} AI apps across {categories} categories**",
        ),
        (
            ROOT / "CONTRIBUTING.md",
            re.compile(r"\*\*\d+ hand-picked AI apps across \d+ categories\*\*"),
            f"**{apps} hand-picked AI apps across {categories} categories**",
        ),
        (
            ROOT / "assets" / "logo.svg",
            re.compile(r"(<text\b[^>]*>)\d+ apps · \d+ categories(</text>)"),
            rf"\g<1>{apps} apps · {categories} categories\g<2>",
        ),
        (
            ROOT / "assets" / "social-preview.svg",
            re.compile(r'(<text\b[^>]*fill="#22D3EE">)\d+(</text>)'),
            rf"\g<1>{apps}\g<2>",
        ),
        (
            ROOT / "assets" / "social-preview.svg",
            re.compile(r'(<text\b[^>]*fill="#A78BFA">)\d+(</text>)'),
            rf"\g<1>{categories}\g<2>",
        ),
        (
            ROOT / "assets" / "social-preview.svg",
            re.compile(
                r"(  <!-- category-chips:start -->\n).*?(\n  <!-- category-chips:end -->)",
                re.DOTALL,
            ),
            replace_chips,
        ),
        (
            ROOT / ".github" / "PULL_REQUEST_TEMPLATE.md",
            re.compile(r"(<!-- One of: )[^\n]*( -->)"),
            rf"\g<1>{', '.join(category_names)}\g<2>",
        ),
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="don't write anything; fail if anything is out of date",
    )
    args = parser.parse_args()

    text = readme_text()
    apps, categories = counts(text)
    category_names, _ = categories_and_entries(text)

    stale = []
    for path, pattern, replacement in build_specs(apps, categories, category_names):
        original = path.read_text(encoding="utf-8")
        updated, hits = pattern.subn(replacement, original)
        if hits != 1:
            raise SystemExit(
                f"{path.relative_to(ROOT)}: expected exactly one match, found {hits}"
            )
        if updated != original:
            stale.append(path.relative_to(ROOT))
            if not args.check:
                path.write_text(updated, encoding="utf-8")

    unique = sorted(set(stale))
    if args.check:
        if unique:
            print("Out of date: " + ", ".join(map(str, unique)))
            print("Run: python -m scripts.sync_counts")
            raise SystemExit(1)
        print("Counts and chips are in sync.")
    elif unique:
        print("Updated: " + ", ".join(map(str, unique)))
    else:
        print("Counts and chips already in sync.")


if __name__ == "__main__":
    main()
