"""Informational checks for files generated from README.md.

These are run by CI with continue-on-error: true. A failure means the generated
totals/chips are stale; the sync-counts workflow fixes them automatically after
a merge to main. Run `python -m scripts.sync_counts` locally to fix them sooner.
"""

import re
import subprocess
import sys
import unittest

from scripts.readme_stats import ROOT, categories_and_entries, counts, readme_text

README = readme_text()
CONTRIBUTING = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
LOGO = (ROOT / "assets" / "logo.svg").read_text(encoding="utf-8")
SOCIAL_PREVIEW = (ROOT / "assets" / "social-preview.svg").read_text(encoding="utf-8")


class GeneratedAssetsTests(unittest.TestCase):
    def test_summary_counts_match_list(self):
        categories, entries = categories_and_entries(README)
        summary = re.search(
            r"\*\*Total: (\d+) AI apps across (\d+) categories\*\*", README
        )
        self.assertIsNotNone(summary, "README summary line is missing or malformed")
        self.assertEqual(int(summary.group(1)), sum(map(len, entries.values())))
        self.assertEqual(int(summary.group(2)), len(categories))

    def test_contributing_summary_matches_readme(self):
        categories, entries = categories_and_entries(README)
        summary = re.search(
            r"\*\*(\d+) hand-picked AI apps across (\d+) categories\*\*",
            CONTRIBUTING,
        )
        self.assertIsNotNone(summary, "Contributing summary is missing or malformed")
        self.assertEqual(int(summary.group(1)), sum(map(len, entries.values())))
        self.assertEqual(int(summary.group(2)), len(categories))

    def test_svg_counts_match_readme(self):
        apps, categories = counts(README)

        badge = re.search(r"(<text\b[^>]*>)(\d+ apps · \d+ categories)(</text>)", LOGO)
        self.assertIsNotNone(badge, "logo.svg count badge is missing or malformed")
        self.assertEqual(badge.group(2), f"{apps} apps · {categories} categories")

        social_apps = re.search(r'<text\b[^>]*fill="#22D3EE">(\d+)</text>', SOCIAL_PREVIEW)
        social_categories = re.search(
            r'<text\b[^>]*fill="#A78BFA">(\d+)</text>', SOCIAL_PREVIEW
        )
        self.assertIsNotNone(social_apps, "social-preview.svg app count is missing")
        self.assertIsNotNone(social_categories, "social-preview.svg category count is missing")
        self.assertEqual(int(social_apps.group(1)), apps)
        self.assertEqual(int(social_categories.group(1)), categories)

    def test_social_preview_has_a_chip_for_every_category(self):
        category_names, _ = categories_and_entries(README)
        block = re.search(
            r"<!-- category-chips:start -->\n(.*?)\n  <!-- category-chips:end -->",
            SOCIAL_PREVIEW,
            re.DOTALL,
        )
        self.assertIsNotNone(block, "social-preview.svg chip markers are missing")
        chips = re.findall(r'<rect\b[^>]*fill="#FFFFFF"', block.group(1))
        self.assertEqual(len(chips), len(category_names))

    def test_all_generated_files_are_in_sync(self):
        result = subprocess.run(
            [sys.executable, "-m", "scripts.sync_counts", "--check"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
