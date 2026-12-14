import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval"))

from corpora import _se_text, _wikinews_text  # noqa: E402


class StackExchangeTextTest(unittest.TestCase):
    def test_keeps_only_the_writers_prose(self):
        md = ("I'm confused about this sentence:\n\n> He has went to the store.\n\n"
              "Is **has went** correct? See [this answer](https://ell.stackexchange.com/a/1) and `x`.\n\n"
              "    code line\n\n![pic](http://x/y.png)\n```\nfenced\n```\n<blockquote>quoted</blockquote>\n"
              "  [1]: https://example.com\n\nThanks &amp; regards.")
        self.assertEqual(_se_text(md), "I'm confused about this sentence:\n\nIs has went correct? See this answer "
                                       "and .\n\nThanks & regards.")

    def test_indented_line_inside_a_paragraph_is_text(self):
        self.assertEqual(_se_text("First line\n    continued here."), "First line continued here.")

    def test_headings_and_lists_keep_their_text(self):
        self.assertEqual(_se_text("Intro.\n\n- one\n- two\n\n## Heading\nAfter."),
                         "Intro.\n\none two\n\nHeading\n\nAfter.")


class WikinewsTextTest(unittest.TestCase):
    def test_keeps_only_the_article(self):
        wikitext = ("{{date|March 3, 2015}}{{Infobox|a={{nested|b}}}}\n"
                    "'''Paris''' The [[w:Paris|French capital]] saw [[rain]] today.<ref>BBC</ref> "
                    "[[File:x.jpg|thumb|A [[cloud]] over Paris]]\n\n{| class=\"wikitable\"\n| a || b\n|}\n"
                    "== Details ==\nMore with [http://bbc.co.uk the BBC] and <!-- hidden --> text.\n\n"
                    "== Related news ==\n* [[Older story]]\n== Sources ==\n* {{source|url=x}}\n"
                    "[[Category:Weather]]\n{{publish}}")
        self.assertEqual(_wikinews_text(wikitext), "Paris The French capital saw rain today.\n\n"
                                                   "More with the BBC and text.")


if __name__ == "__main__":
    unittest.main()
