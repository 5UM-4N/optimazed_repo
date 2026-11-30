import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import check_docs


class SlugTests(unittest.TestCase):
    def test_cyrillic_and_punctuation(self):
        self.assertEqual(check_docs.slugify("Привет, мир!"), "привет-мир")

    def test_inline_markdown_is_stripped(self):
        self.assertEqual(
            check_docs.slugify("[Skills](skills.md) и `agents`"),
            "skills-и-agents",
        )

    def test_duplicate_headings_get_suffixes(self):
        text = "# Раздел\n\n## Раздел\n\n## Раздел\n"
        self.assertEqual(check_docs.heading_slugs(text), ["раздел", "раздел-1", "раздел-2"])

    def test_fenced_code_is_ignored(self):
        text = "# Заголовок\n\n```text\n# Не заголовок\n[ссылка](missing.md)\n```\n"
        self.assertEqual(check_docs.heading_slugs(text), ["заголовок"])
        self.assertEqual(check_docs.link_targets(text), [])


if __name__ == "__main__":
    unittest.main()
