#!/usr/bin/env python3
"""Check that the smoke script cannot leave drafts ready for publication.

Run with: python3 -m unittest discover --start-directory tests --verbose
These tests use temporary sites and a fake Zola command. They need only Python's
standard library and Bash; they neither build the real site nor access networks.
"""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest


ROOT = Path(__file__).resolve().parents[1]


class SmokeScriptTests(unittest.TestCase):
    def run_fixture(self, mode="success", failing_suite=False, teaching="published"):
        temporary = tempfile.TemporaryDirectory(prefix="zola-smoke-test-")
        self.addCleanup(temporary.cleanup)
        directory = Path(temporary.name)
        site = directory / "site"
        site.mkdir()
        (site / "tests").mkdir()
        shutil.copy2(ROOT / "test.sh", site / "test.sh")
        shutil.copy2(ROOT / "tests/check_output.py", site / "tests/check_output.py")
        (site / "content").mkdir()
        if teaching != "absent":
            # Only a top-level setting in the page frontmatter can make it a draft.
            flag = "  draft=true  # Preview only\n" if teaching == "draft" else ""
            (site / "content/teaching.md").write_text(
                '+++\ntitle = "Teaching"\n' + flag + '[extra]\ndraft = true\n+++\nExample:\ndraft = true\n')
        # Supply a real, passing discovery target. Python 3.14 reports empty
        # test discovery as an error; the marker also proves this suite ran.
        (site / "tests" / "test_fixture.py").write_text(textwrap.dedent('''\
            from pathlib import Path
            import unittest

            class FixtureTest(unittest.TestCase):
                def test_production_exists(self):
                    self.assertTrue(Path("public/about/index.html").is_file())
                    Path("regression-ran").touch()
        '''))

        # Use a separate caller directory to also exercise test.sh's directory
        # handling: every generated file should stay inside the fixture site.
        caller = directory / "caller"
        caller.mkdir()
        executables = directory / "bin"
        executables.mkdir()
        zola = executables / "zola"
        zola.write_text("#!" + sys.executable + "\n" + textwrap.dedent('''\
            import json
            import os
            from pathlib import Path
            import sys

            arguments = sys.argv[1:]
            with Path("commands.jsonl").open("a") as log:
                log.write(json.dumps(arguments) + "\\n")
            mode = os.environ["SMOKE_FIXTURE_MODE"]
            if arguments == ["check"]:
                sys.exit(0)
            if not arguments or arguments[0] != "build":
                sys.exit("Unexpected fixture command: " + repr(arguments))

            drafts = "--drafts" in arguments
            output = Path(arguments[arguments.index("--output-dir") + 1]
                          if "--output-dir" in arguments else "public")
            output.mkdir(parents=True, exist_ok=True)
            if drafts and mode == "draft-failure":
                (output / "partial.html").write_text("Incomplete draft build")
                sys.exit(17)

            base = (arguments[arguments.index("--base-url") + 1]
                    if "--base-url" in arguments else "https://example.test/")
            (output / "robots.txt").write_text("Sitemap: " + base + "sitemap.xml")
            loc = base + ("missing/" if mode == "bad-sitemap" else "about/")
            (output / "sitemap.xml").write_text("<urlset><url><loc>" + loc + "</loc></url></urlset>")
            if not (mode == "missing-cv" and not drafts):
                (output / "New CV.pdf").write_bytes(b"PDF fixture")
            href = base + "New%20CV.pdf?download=1#page=2"
            if mode == "root-link":
                href = "/New%20CV.pdf"
            home = '<a href="' + href + '">CV</a>'
            if mode == "broken-controls" and drafts:
                home += '<button id="a" aria-controls="missing">Open</button><em id="a">Text</em>'
                home += '<a href="about/#missing">About</a><img src="lost.png">'
            (output / "index.html").write_text(home)

            pages = ["about", "research", "cn/about", "ja/about"]
            teaching = os.environ["SMOKE_TEACHING"]
            if teaching == "published" or (drafts and teaching == "draft"):
                pages.append("teaching")
            if not drafts and mode == "missing-teaching":
                pages.remove("teaching")
            if drafts and mode == "missing-teaching-preview":
                pages.remove("teaching")
            if not drafts and mode == "leaked-teaching":
                pages.append("teaching")
            if not drafts and mode == "missing-production":
                pages.remove("research")
            if (drafts and mode != "missing-draft") or mode == "leaked-draft":
                pages.append("test")
            for page in pages:
                destination = output / page / "index.html"
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_text("Fixture page")
        '''))
        zola.chmod(0o755)

        if failing_suite:
            (site / "tests" / "test_failure.py").write_text(textwrap.dedent('''\
                import unittest

                class RegressionTest(unittest.TestCase):
                    def test_failure(self):
                        self.fail("Fixture regression must block publication")
            '''))

        environment = os.environ.copy()
        environment["PATH"] = str(executables) + os.pathsep + environment["PATH"]
        environment["SMOKE_FIXTURE_MODE"] = mode
        environment["SMOKE_TEACHING"] = teaching
        result = subprocess.run(
            ["bash", str(site / "test.sh")], cwd=caller, env=environment,
            text=True, capture_output=True, timeout=30,
        )
        commands = [json.loads(line) for line in
                    (site / "commands.jsonl").read_text().splitlines()]
        self.assertEqual(list(caller.iterdir()), [], "Build output escaped the site directory")
        return result, site, commands

    def assert_drafts_cleaned(self, site, commands):
        self.assertEqual(list(site.glob(".zola-drafts.*")), [],
                         "Temporary draft output survived the smoke script")
        draft_command = next(command for command in commands if "--drafts" in command)
        self.assertIn("--output-dir", draft_command,
                      "Drafts must have their own output directory")
        draft_output = Path(draft_command[draft_command.index("--output-dir") + 1])
        self.assertNotEqual(draft_output.resolve(), (site / "public").resolve())
        self.assertFalse(draft_output.exists(), "Draft build directory was not removed")

    def test_success_keeps_production_and_cleans_drafts(self):
        result, site, commands = self.run_fixture()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual([command[0] for command in commands], ["build", "build", "check"])
        for page in ("about", "research", "teaching", "cn/about", "ja/about"):
            self.assertTrue((site / "public" / page / "index.html").is_file())
        self.assertTrue((site / "regression-ran").is_file(), "The discovered suite did not run")
        self.assertFalse((site / "public" / "test").exists())
        self.assert_drafts_cleaned(site, commands)

    def test_failed_draft_build_cleans_partial_output_and_stops_checks(self):
        result, site, commands = self.run_fixture(mode="draft-failure")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual([command[0] for command in commands], ["build", "build"])
        self.assert_drafts_cleaned(site, commands)

    def test_broken_output_stops_release_before_external_checks(self):
        cases = {
            "missing-cv": ["New CV.pdf"],
            "bad-sitemap": ["sitemap.xml", "missing/index.html"],
            "root-link": ["links outside"],
            "broken-controls": ["missing control target", "invalid ID", "missing anchor", "lost.png"],
        }
        for mode, messages in cases.items():
            with self.subTest(mode=mode):
                result, site, commands = self.run_fixture(mode=mode)
                self.assertNotEqual(result.returncode, 0)
                for message in messages:
                    self.assertIn(message, result.stdout, result.stderr)
                self.assertEqual([cmd[0] for cmd in commands], ["build", "build"])
                self.assertFalse((site / "regression-ran").exists())
                self.assert_drafts_cleaned(site, commands)

    def test_missing_pages_or_drafts_in_production_fail_validation(self):
        for mode in ("missing-production", "missing-teaching", "missing-draft", "leaked-draft"):
            with self.subTest(mode=mode):
                result, site, commands = self.run_fixture(mode=mode)
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual([command[0] for command in commands], ["build", "build"])
                self.assert_drafts_cleaned(site, commands)

    def test_optional_teaching_can_be_drafted_or_omitted(self):
        for teaching in ("draft", "absent"):
            with self.subTest(teaching=teaching):
                result, site, commands = self.run_fixture(teaching=teaching)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertFalse((site / "public/teaching").exists())
                self.assertEqual(commands[-1], ["check"])
                self.assert_drafts_cleaned(site, commands)

    def test_drafted_teaching_must_only_appear_in_the_preview(self):
        for mode in ("leaked-teaching", "missing-teaching-preview"):
            with self.subTest(mode=mode):
                result, site, commands = self.run_fixture(mode=mode, teaching="draft")
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("teaching", result.stdout.lower())
                self.assertEqual([command[0] for command in commands], ["build", "build"])
                self.assert_drafts_cleaned(site, commands)

    def test_discovered_regression_failure_stops_later_checks(self):
        result, site, commands = self.run_fixture(failing_suite=True)
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Fixture regression must block publication", result.stderr)
        self.assertEqual([command[0] for command in commands], ["build", "build"])
        self.assert_drafts_cleaned(site, commands)


if __name__ == "__main__":
    unittest.main(verbosity=2)
