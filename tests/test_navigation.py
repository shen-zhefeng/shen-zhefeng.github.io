#!/usr/bin/env python3
"""Build isolated fixture sites and check the URLs readers actually receive.

Run with: python3 tests/test_navigation.py
Only Python's standard library and the project's Zola executable are required.
Temporary copies keep fixture pages and drafts out of the real public/ folder.
"""

from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import unittest

from check_output import Page, check_release

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://example.test/portfolio/"


class NavigationParser(HTMLParser):
    """Collect visible link labels and destinations from the three menus."""

    def __init__(self):
        super().__init__()
        self.menu = None
        self.links = {"splash-menu": [], "bottom-menu": [], "lang-links": []}
        self.anchor = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "nav":
            classes = attrs.get("class", "").split()
            self.menu = next((name for name in self.links if name in classes), None)
        elif tag == "a" and self.menu:
            self.anchor = (attrs.get("href"), [])

    def handle_data(self, data):
        if self.anchor:
            self.anchor[1].append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.anchor:
            href, text = self.anchor
            self.links[self.menu].append((" ".join("".join(text).split()), href))
            self.anchor = None
        elif tag == "nav":
            self.menu = None


class NavigationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="zola-navigation-")
        self.addCleanup(self.temp.cleanup)
        self.site = Path(self.temp.name)
        # Exercise the actual templates with predictable pages and menu settings.
        # Authors can change names, translations, the CV and Teaching independently.
        shutil.copytree(ROOT / "templates", self.site / "templates")
        shutil.copy2(ROOT / "tests/fixtures/navigation.toml", self.site / "config.toml")
        for suffix in ("", ".cn", ".ja"):
            for page in ("about", "research"):
                self.write_content(page + suffix + ".md",
                                   f'title = "{page.title()}"\n[extra]\nmultilingual = true')
        self.write_content("more.md", 'title = "More"')
        self.write_content("teaching.md", 'title = "Teaching"')
        self.write_content("teaching/_index.md", 'title = "Courses"\nrender = false')
        self.write_content("teaching/_index.cn.md", 'title = "教学"\nrender = false\nhidden = true')
        for course in ("course-example-1", "course-example-2"):
            self.write_content("teaching/" + course + ".md", 'title = "Course"')
        self.output = self.site / "build"

    def edit_config(self, old, new):
        config = self.site / "config.toml"
        text = config.read_text()
        self.assertIn(old, text, "Configuration fixture no longer matches the project")
        config.write_text(text.replace(old, new, 1))

    def append_menu(self, entries):
        self.edit_config("]\n\nsam_bottom_menu", ",\n" + entries + "\n]\n\nsam_bottom_menu")

    def write_content(self, path, frontmatter, body="Fixture content."):
        target = self.site / "content" / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("+++\n" + frontmatter + "\n+++\n" + body + "\n")

    def build(self, drafts=False, base=BASE, preview_checks=False):
        command = [os.environ.get("ZOLA_BIN", "zola"), "build", "--force",
                   "--base-url", base, "--output-dir", str(self.output)]
        if drafts:
            command.append("--drafts")
        env = os.environ.copy()
        env["SAM_CHECK_DRAFTS"] = "1" if preview_checks else ""
        result = subprocess.run(command, cwd=self.site, env=env, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def links(self, path, region):
        parser = NavigationParser()
        parser.feed((self.output / path / "index.html").read_text())
        return parser.links[region]

    def test_error_page_home_links_agree_with_or_without_a_trailing_slash(self):
        for base in (BASE.rstrip("/"), BASE, "https://example.test"):
            with self.subTest(base=base):
                self.build(base=base)
                parser = NavigationParser()
                parser.feed((self.output / "404.html").read_text())
                home = base.rstrip("/") + "/"
                self.assertEqual(parser.links["bottom-menu"][-1][1], home)
                self.assertEqual((self.output / "404.html").read_text().count(
                    'href="' + home + '"'), 2)

    def test_optional_about_translation_can_move_or_be_omitted(self):
        self.write_content("about.ja.md", 'title = "Profile"\nslug = "profile"')
        self.build()
        self.assertIn(("名前", BASE + "ja/profile/"), self.links("ja", "splash-menu"))
        self.assertTrue((self.output / "ja/profile/index.html").is_file())
        (self.site / "content/about.ja.md").unlink()
        self.build()
        self.assertIn(("名前", BASE + "about/"), self.links("ja", "splash-menu"))
        self.assertNotIn(("日本語", BASE + "ja/profile/"), self.links("about", "lang-links"))

    def test_custom_menu_labels_and_external_links(self):
        # A missing key and no key must both fall back to the editable label.
        self.edit_config('text = "Name", translation_key = "menu_name"', 'text = "Biography renamed"')
        self.append_menu('''{ text = "Publications", link = "/research" },
        { text = "Untranslated label", translation_key = "menu_new", link = "/more" },
        { text = "External", link = "https://example.org/papers?q=1#recent" },
        { text = "Protocol-relative", link = "//example.org/papers" }''')
        for drafts in (False, True):
            self.build(drafts=drafts)
            for language in ("", "cn", "ja"):
                for path, region in ((language, "splash-menu"),
                                     (language + "/about" if language else "about", "bottom-menu")):
                    links = self.links(path, region)
                    prefix = language + "/" if language else ""
                    self.assertIn(("Biography renamed", BASE + prefix + "about/"), links)
                    self.assertIn(("Publications", BASE + "research"), links)
                    self.assertIn(("Untranslated label", BASE + "more"), links)
                    self.assertIn(("External", "https://example.org/papers?q=1#recent"), links)
                    self.assertIn(("Protocol-relative", "//example.org/papers"), links)

    def test_personalized_name_uses_the_translation_in_both_menus(self):
        self.edit_config('menu_name = "Name"', 'menu_name = "Ada Example"')
        self.edit_config('menu_name = "姓名"', 'menu_name = "艾达"')
        self.edit_config('menu_name = "名前"', 'menu_name = "エイダ"')
        self.build()
        for code, name in (("", "Ada Example"), ("cn", "艾达"), ("ja", "エイダ")):
            prefix = code + "/" if code else ""
            expected = (name, BASE + prefix + "about/")
            self.assertIn(expected, self.links(code, "splash-menu"))
            self.assertIn(expected, self.links(prefix + "research", "bottom-menu"))

    def test_localized_home_about_research_and_untranslated_page_fallback(self):
        self.build()
        research_languages = (("", "English"), ("cn", "中文"), ("ja", "日本語"))
        for code, name, home, research, teaching, more in (
                ("", "Name", "Start", "Research", "Teaching", "More"),
                ("cn", "姓名", "主页", "研究", "教学", "更多"),
                ("ja", "名前", "ホーム", "研究", "教育", "もっと")):
            prefix = code + "/" if code else ""
            splash = self.links(code, "splash-menu")
            bottom = self.links(prefix + "about", "bottom-menu")
            research_bottom = self.links(prefix + "research", "bottom-menu")
            for links in (splash, bottom, research_bottom):
                self.assertIn((name, BASE + prefix + "about/"), links)
                self.assertIn((research, BASE + prefix + "research/"), links)
                # The landing pages have no translations. The Chinese Teaching
                # section is separate from the page linked by the menu.
                self.assertIn((teaching, BASE + "teaching/"), links)
                self.assertIn((more, BASE + "more/"), links)
                self.assertIn(("CV", BASE + "sample.pdf"), links)
            self.assertIn((home, BASE + prefix), bottom)
            self.assertIn((home, BASE + prefix), research_bottom)
            self.assertCountEqual(self.links(prefix + "research", "lang-links"), [
                (label, BASE + (other + "/" if other else "") + "research/")
                for other, label in research_languages if other != code
            ])

    def test_nested_translations_use_actual_custom_permalinks(self):
        self.write_content("courses/_index.md", 'title = "Courses"')
        self.write_content("courses/_index.cn.md", 'title = "课程"')
        self.write_content("courses/topic.md", 'title = "Topic"\n[extra]\nmultilingual = true')
        self.write_content("courses/topic.cn.md", 'title = "主题"\nslug = "topic-cn"\n[extra]\nmultilingual = true')
        self.write_content("courses/topic.ja.md", 'title = "Draft translation"\ndraft = true')
        self.append_menu('{ text = "Topic", page = "courses/topic.md", link = "/courses/topic" },\n'
                         '{ text = "Courses", page = "courses/_index.md", link = "/courses" }')
        self.build()
        self.assertEqual(self.links("courses/topic", "lang-links"),
                         [("中文", BASE + "cn/courses/topic-cn/")])
        self.assertEqual(self.links("cn/courses/topic-cn", "lang-links"),
                         [("English", BASE + "courses/topic/")])
        self.assertIn(("Topic", BASE + "cn/courses/topic-cn/"), self.links("cn", "splash-menu"))
        self.assertIn(("Courses", BASE + "cn/courses/"), self.links("cn", "splash-menu"))
        self.assertIn(("Topic", BASE + "courses/topic/"), self.links("ja", "splash-menu"))

    def test_custom_language_links_use_real_translation_or_explicit_path(self):
        self.write_content("custom.md", '''title = "Custom"
[extra]
lang_links = [{ code = "cn" }, { code = "ja" },
              { code = "de", text = "Deutsch", path = "https://example.org/de/" },
              { code = "xx", path = "/custom-override/" }]''')
        self.write_content("custom.cn.md", 'title = "自定义"\nslug = "custom-cn"')
        self.build()
        self.assertEqual(self.links("custom", "lang-links"), [
            ("中文", BASE + "cn/custom-cn/"),
            ("Deutsch", "https://example.org/de/"),
            ("xx", "/custom-override/"),
        ])

    def add_teaching_translations(self):
        self.write_content("teaching.cn.md", 'title = "教学"')
        self.write_content("teaching.ja.md", 'title = "教育"\nslug = "courses"')

    def test_release_checks_use_zolas_actual_paths_and_draft_flags(self):
        self.add_teaching_translations()
        self.edit_config("hide_teaching = false", "hide_teaching = true")
        self.write_content("teaching.md", 'title = "Teaching"\n  draft=true # Preview only')
        self.write_content("teaching.cn.md", 'title = "教学"\npath = "classes/spring"')
        self.write_content("about.ja.md", 'title = "About"\nslug = "profile"\n[extra]\ndraft = true')
        with (self.site / "config.toml").open("a") as config:
            config.write('\n[link_checker]\nskip_prefixes = ["https://papers.test/manual/"]\n')
        self.build()
        production = self.output
        self.assertNotIn("sam-check-", (production / "index.html").read_text())
        self.output = self.site / "preview"
        self.build(drafts=True, preview_checks=True)
        pages = {p.relative_to(self.output).as_posix(): Page(p) for p in self.output.rglob("*.html")}
        self.assertEqual(pages["index.html"].skip_prefixes, ["https://papers.test/manual/"])
        self.assertFalse(pages["ja/profile/index.html"].draft)
        errors = Counter()
        check_release(pages, production, errors)
        self.assertEqual(len(errors), 4, errors)
        for path, source in (("classes/spring", "teaching.cn.md"), ("ja/courses", "teaching.ja.md"),
                             ("teaching/course-example-1", "teaching/course-example-1.md"),
                             ("teaching/course-example-2", "teaching/course-example-2.md")):
            self.assertTrue(any(path + "/index.html" in message and source in message for message in errors),
                            errors)

    def test_hiding_teaching_only_removes_menu_links(self):
        self.add_teaching_translations()
        self.edit_config("hide_teaching = false", "hide_teaching = true")
        self.build()
        for path in ("teaching", "cn/teaching", "ja/courses", "teaching/course-example-1", "teaching/course-example-2"):
            self.assertTrue((self.output / path / "index.html").is_file(), path)
        self.assert_teaching_hidden()

    def assert_teaching_hidden(self):
        for code in ("", "cn", "ja"):
            for _, url in self.links(code, "splash-menu"):
                self.assertNotIn("/teaching", url)
                self.assertNotIn("/ja/courses", url)
            about = code + "/about" if code else "about"
            for _, url in self.links(about, "bottom-menu"):
                self.assertNotIn("/teaching", url)
                self.assertNotIn("/ja/courses", url)

    def test_hidden_teaching_drafts_do_not_trigger_missing_page_lookup(self):
        self.add_teaching_translations()
        self.edit_config("hide_teaching = false", "hide_teaching = true")
        self.edit_config('text = "Teaching", translation_key', 'text = "Courses renamed", translation_key')
        # Keep the non-rendered English structural parent available to Zola.
        teaching_files = [self.site / "content/teaching.md"]
        teaching_files.extend((self.site / "content").glob("teaching.*.md"))
        teaching_files.extend(path for path in (self.site / "content" / "teaching").glob("*.md")
                              if path.name != "_index.md")
        for path in teaching_files:
            path.write_text(path.read_text().replace("+++\n", "+++\ndraft = true\n", 1))
        for drafts in (False, True):
            self.build(drafts=drafts)
            self.assertEqual((self.output / "teaching/index.html").exists(), drafts)
            self.assertEqual((self.output / "cn/teaching/index.html").exists(), drafts)
            self.assertEqual((self.output / "ja/courses/index.html").exists(), drafts)
            for course in ("course-example-1", "course-example-2"):
                self.assertEqual((self.output / "teaching" / course / "index.html").exists(), drafts)
            self.assert_teaching_hidden()

    def test_section_menu_without_custom_entries_stays_in_current_language(self):
        config = self.site / "config.toml"
        text = config.read_text()
        start = text.index("sam_menu = [")
        end = text.index("]\n\nsam_bottom_menu", start) + 1
        config.write_text(text[:start] + text[end:])
        self.write_content("courses/_index.md", 'title = "Courses"')
        self.write_content("courses/_index.cn.md", 'title = "课程"')
        self.build()
        self.assertIn(("课程", BASE + "cn/courses/"), self.links("cn/about", "bottom-menu"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
