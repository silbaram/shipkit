"""Regression tests for Korean and English documentation checks."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_docs import check


class DocumentationTests(unittest.TestCase):
    def test_encoded_sections_duplicate_headings_and_relative_images(self):
        pages = {
            'docs/start.md': '[EN](start.en.md)\n## 시작\n## 시작\n[다시](#시작-1)\n![그림](../a%20b.png)',
            'docs/start.en.md': '[KO](start.md#%EC%8B%9C%EC%9E%91)\n[Web](https://example.org)\n'
                                '```md\n[Example](missing.md)\n```',
        }
        errors, counts = check(set(pages) | {'a b.png'}, pages)
        self.assertEqual(errors, [])
        self.assertEqual(counts, {'links': 4, 'sections': 2})

    def test_reports_source_lines_and_missing_language_switch(self):
        pages = {
            'guide.md': '[EN](guide.en.md#gone)\n![image](Ship.png)',
            'guide.en.md': '# Overview',
            'orphan.en.md': '# Missing translation',
        }
        errors, _ = check(set(pages) | {'ship.png'}, pages)
        self.assertIn('guide.md:1: missing heading guide.en.md#gone', errors)
        self.assertIn('guide.md:2: missing target Ship.png', errors)
        self.assertIn('guide.en.md: missing language link to guide.md', errors)
        self.assertIn('orphan.en.md: missing translation orphan.md', errors)

    def test_english_default_uses_korean_suffix(self):
        pages = {'CLAUDE.md': '[KO](CLAUDE.ko.md)', 'CLAUDE.ko.md': '[EN](CLAUDE.md)'}
        self.assertEqual(check(set(pages), pages)[0], [])
