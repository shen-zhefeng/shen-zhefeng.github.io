#!/usr/bin/env python3
"""Exercise the rendered-link checker without contacting external websites."""

import contextlib
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError, URLError

import check_external


class ExternalLinkTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="zola-external-")
        self.addCleanup(directory.cleanup)
        self.public = Path(directory.name) / "public"
        self.public.mkdir()
        (self.public / "robots.txt").write_text("Sitemap: https://example.test/people/lee/sitemap.xml")
        self.home = self.public.parent / "preview.html"
        self.home.write_text('<head><meta name="sam-check-home" content="en">'
                             '<meta name="sam-check-skip" content="https://papers.test/manual/"></head>')

    def test_published_anchors_only_with_queries_and_configured_exceptions(self):
        (self.public / "index.html").write_text('''
            <a href="https://papers.test/a?v=1&amp;lang=en#p1">Paper</a>
            <details><a href="//papers.test/a?v=1&amp;lang=en#p2">Proof</a></details>
            <template><a href="https://papers.test/a?v=2">Note</a></template>
            <a href="https://papers.test/manual/check">Skipped by configuration</a>
            <a href="https://papers.test/manual-extra">Check this one</a>
            <a href="https://example.test/people/lee/cv.pdf">Local</a>
            <a href="../page/">Relative</a><a href="#intro">Intro</a>
            <a href="mailto:author@example.test">Email</a>
            <img src="https://images.test/example.png">
            <code>&lt;a href="https://example.net/"&gt;</code>
        ''')
        (self.public / "research").mkdir()
        (self.public / "research/index.html").write_text(
            '<a href="https://papers.test/a?v=1&amp;lang=en">Same paper</a>')
        with patch.object(check_external, "probe", return_value="HTTP 404") as probe:
            output = StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(check_external.check(self.public, self.home), 1)
        self.assertCountEqual([call[0][0] for call in probe.call_args_list], [
            "https://papers.test/a?v=1&lang=en", "https://papers.test/a?v=2",
            "https://papers.test/manual-extra",
        ])
        self.assertIn("HTTP 404 for https://papers.test/a?v=1&lang=en in index.html, research/index.html",
                      output.getvalue())

    def test_unconfigured_exceptions_and_body_content_cannot_hide_a_broken_url(self):
        self.home.write_text('<head><meta name="sam-check-home" content="en"></head>'
                             '<body><meta name="sam-check-skip" content="https://papers.test/"></body>')
        url = "https://papers.test/manual/paper"
        (self.public / "index.html").write_text(f'<a href="{url}">Article</a>')
        with patch.object(check_external, "probe", return_value=None) as probe:
            with contextlib.redirect_stdout(StringIO()):
                self.assertEqual(check_external.check(self.public, self.home), 0)
            probe.assert_called_once_with(url)

    @patch("check_external.urlopen")
    def test_missing_and_forbidden_destinations_stop_immediately(self, fetch):
        for status in (403, 404):
            with self.subTest(status=status):
                fetch.reset_mock()
                url = "https://papers.test/paper"
                fetch.side_effect = HTTPError(url, status, "Unavailable", {}, None)
                self.assertEqual(check_external.probe(url), f"HTTP {status}")
                self.assertEqual(fetch.call_count, 1)

    @patch("check_external.time.sleep")
    @patch("check_external.urlopen")
    def test_retry_temporary_errors_and_keep_network_diagnostics_separate(self, fetch, sleep):
        url = "https://papers.test/数学.pdf?name=A%20B"
        success = MagicMock()
        success.__enter__.return_value.status = 200
        fetch.side_effect = [HTTPError(url, 503, "Busy", {}, None), success]
        self.assertIsNone(check_external.probe(url))
        self.assertEqual(fetch.call_count, 2)
        request = fetch.call_args[0][0]
        self.assertEqual(request.get_method(), "GET")
        self.assertEqual(request.full_url, "https://papers.test/%E6%95%B0%E5%AD%A6.pdf?name=A%20B")
        fetch.reset_mock()
        fetch.side_effect = URLError("unreachable")
        message = check_external.probe(url)
        self.assertIn("Network error", message)
        self.assertIn("unreachable", message)
        self.assertEqual(fetch.call_count, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
