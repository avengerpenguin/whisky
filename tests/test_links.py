import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from invoke.exceptions import Exit

from tasks import links


class BuiltSiteLinksTest(unittest.TestCase):
    def test_checks_local_paths_and_ignores_external_links(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            review = root / "review"
            review.mkdir()
            (root / "index.html").write_text("Home", encoding="utf-8")
            (review / "index.html").write_text(
                '<a href="../">Relative home</a>'
                '<a href="/review/?note=ginger#nose">Root-relative review</a>'
                '<a href="https://whisky.ninja/review/">Published review</a>'
                '<a href="https://example.org/missing/">External link</a>'
                '<a href="#nose">Fragment</a>'
                '<a href="mailto:editor@example.org">Email</a>',
                encoding="utf-8",
            )
            links.body(None, directory)

    def test_missing_paths_fail(self):
        urls = ("/missing/", "../missing/", "https://whisky.ninja/missing/")
        with TemporaryDirectory() as directory:
            review = Path(directory) / "review"
            review.mkdir()
            for url in urls:
                with self.subTest(url=url):
                    (review / "index.html").write_text(f'<a href="{url}">Link</a>', encoding="utf-8")
                    with self.assertRaisesRegex(Exit, "1 broken internal links"):
                        links.body(None, directory)

    def test_empty_build_fails(self):
        with TemporaryDirectory() as directory:
            with self.assertRaisesRegex(Exit, "No built HTML"):
                links.body(None, directory)
