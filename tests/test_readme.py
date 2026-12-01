"""Blocking checks for hand-written content in README.md and CONTRIBUTING.md."""

import re
import unittest

from scripts.readme_stats import ROOT, categories_and_entries, readme_text

README = readme_text()
CONTRIBUTING = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")


class ReadmeTests(unittest.TestCase):
    def test_contributing_category_table_matches_readme(self):
        categories, _ = categories_and_entries(README)
        table_categories = re.findall(
            r"^\s*\|\s*\d+\s*\|\s*(.*?)\s*\|$", CONTRIBUTING, re.MULTILINE
        )
        self.assertEqual(table_categories, categories)

    def test_entries_are_alphabetical_within_categories(self):
        _, entries = categories_and_entries(README)
        for category, names in entries.items():
            with self.subTest(category=category):
                self.assertEqual(names, sorted(names, key=str.casefold))


if __name__ == "__main__":
    unittest.main()
