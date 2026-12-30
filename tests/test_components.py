#!/usr/bin/env python3
"""Build Tera 2 component fixtures: escaping, inline flow, rich bodies, and raw examples."""
from html.parser import HTMLParser
from pathlib import Path
import os
import re
import subprocess
import tempfile
import unittest

from check_external import external_links
from fixture_site import authored_site, sample_site

BODY = r'''
{% <expandable id="block-fixture" trigger='Abstract "A & B" <em>literal</em>'> %}
**Rich block** with $x^2$ and [Research](@/research.md).
[Proof](https://papers.test/proof)
{% </expandable> %}

Before {% <inline_expandable id="inline-fixture" trigger='Note "A & B"'> %}
First paragraph with a [reference](https://papers.test/note).

Second paragraph with **Markdown**.

| Name | Value |
|---|---|
| A | B |

```text
first line
second line
```
{% </inline_expandable> %} after.

{{ <toggle text='Show "A & B"' id="toggle-fixture" /> }}
<div id="toggle-fixture" style="display: none;">Hidden fixture.</div>

{% raw %}
```markdown
{% <expandable id="literal-example" trigger="Literal"> %}
Documentation example.
{% </expandable> %}
```
{% endraw %}
'''


class Markup(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.ids = []
        self.controls = []
        self.deferred_scripts = []
        self.mains = 0
        self.nav_names = []
        self.headings = []
        self.title_text = []
        self.box_clicks = {}
        self.parents = []
        self.inline_parent = None
        self.inline_labels = []
        self.pre_text = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "main":
            self.mains += 1
        if tag == "nav":
            self.nav_names.append(attrs.get("aria-label"))
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.headings.append(tag)
        if tag == "script" and "defer" in attrs and attrs.get("src"):
            self.deferred_scripts.append(attrs["src"])
        if attrs.get("id"):
            self.ids.append(attrs["id"])
        if attrs.get("class") in ("expandable-content", "inline_expandable-content"):
            self.box_clicks[attrs["id"]] = attrs.get("onclick", "")
        if attrs.get("aria-controls"):
            self.controls.append(attrs["aria-controls"])
        if attrs.get("class") == "inline_expandable-container":
            self.inline_parent = self.parents[-1] if self.parents else None
        if attrs.get("id") == "inline-fixture":
            self.inline_labels.append(attrs.get("aria-label"))
        if tag not in {"input", "img", "meta", "link", "br", "hr"}:
            self.parents.append(tag)

    def handle_data(self, data):
        if "h1" in self.parents:
            self.title_text.append(data)
        if "pre" in self.parents:
            self.pre_text.append(data)

    def handle_endtag(self, tag):
        if tag in self.parents:
            reverse_index = self.parents[::-1].index(tag)
            del self.parents[len(self.parents) - reverse_index - 1:]


class ComponentTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="zola-components-")
        self.addCleanup(temp.cleanup)
        self.site = Path(temp.name)
        sample_site(self.site)

    def test_authored_titles_and_landmarks(self):
        # Also validate the actual site without assuming particular languages or paths.
        self.site = self.site / "authored"
        self.site.mkdir()
        authored_site(self.site)
        self.build()
        self.check_landmarks(self.site / "public")

    def build(self):
        result = subprocess.run([os.environ.get("ZOLA_BIN", "zola"), "build", "--force",
                                 "--base-url", "https://example.test/subsite/"],
                                cwd=self.site, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_markup_escaping_inline_flow_and_raw_examples(self):
        for suffix in ("", ".cn", ".ja"):
            (self.site / "content" / ("component-fixture" + suffix + ".md")).write_text(
                '+++\ntitle = "Component fixture"\n+++\n' + BODY)
        self.build()
        links = external_links(self.site / "public", "https://example.test/subsite/", [])
        for url in ("https://papers.test/proof", "https://papers.test/note"):
            self.assertEqual(links[url], {"component-fixture/index.html", "cn/component-fixture/index.html",
                                          "ja/component-fixture/index.html"})
        for language in ("", "cn", "ja"):
            with self.subTest(language=language):
                source = (self.site / "public" / language / "component-fixture/index.html").read_text()
                markup = Markup(source)
                self.assertEqual(markup.inline_parent, "p")
                self.assertEqual(markup.inline_labels, ['Note "A & B"'])
                self.assertTrue(set(markup.controls).issubset(markup.ids))
                self.assertEqual(len(markup.ids), len(set(markup.ids)))
                self.assertNotIn("literal-example", markup.ids)
                self.assertIn("<strong>Rich block</strong>", source)
                self.assertIn("<strong>Markdown</strong>", source)
                self.assertIn("<table>", source)
                self.assertIn("first line\nsecond line", "".join(markup.pre_text))
                self.assertIn("&lt;em&gt;literal&lt;/em&gt;", source)
                self.assertNotIn("<em>literal</em>", source)
                self.assertIn('href="https://example.test/subsite/research/"', source)

    def test_nested_proof_and_note_keep_their_own_controls(self):
        # Both outer and floating boxes need the click event to distinguish
        # text from an inner control. The draft page exercises the interaction.
        (self.site / "content/nesting.md").write_text('''+++
title = "Nested proofs"
+++
{% <expandable id="outer" trigger="Abstract"> %}
<details>
<summary>Proof</summary>

{{ <toggle text="Example" id="example" /> }}
<div id="example" style="display: none;">Example.</div>

</details>

Open a {% <inline_expandable id="note" trigger="note"> %}
[Read more](@/research.md).
{% </inline_expandable> %} here.
{% </expandable> %}
''')
        self.build()
        source = (self.site / "public/nesting/index.html").read_text()
        markup = Markup(source)
        self.assertIn("<summary>Proof</summary>", source)
        self.assertCountEqual(markup.controls, ["outer", "example", "note"])
        self.assertTrue(set(markup.controls).issubset(markup.ids))
        self.assertEqual(set(markup.box_clicks), {"outer", "note"})
        for click in markup.box_clicks.values():
            self.assertIn("event", click)

    def check_landmarks(self, output):
        for path in output.rglob("*.html"):
            with self.subTest(page=path.relative_to(output)):
                markup = Markup(path.read_text())
                self.assertEqual(markup.mains, 1)
                self.assertEqual(markup.headings.count("h1"), 1)
                self.assertTrue("".join(markup.title_text).strip())
                self.assertTrue(markup.nav_names and all(markup.nav_names))
                self.assertEqual(len(markup.nav_names), len(set(markup.nav_names)))

    def test_titles_landmarks_and_markdown_heading_levels(self):
        # A page title sits above the Markdown outline. Language links belong
        # to their own menu, outside that title.
        for suffix in ("", ".cn", ".ja"):
            (self.site / "content" / ("outline" + suffix + ".md")).write_text(
                '+++\ntitle = "Research"\n[extra]\nmultilingual = true\n+++\n'
                '# Papers\n\n## Articles\n\n### Recent\n\n#### Preprints\n\n'
                '##### Detail\n\n`<h1>Example</h1>`\n')
        (self.site / "content/subheadings.md").write_text(
            '+++\ntitle = "Talks"\n+++\n## Upcoming talks\n\n### May\n')
        (self.site / "content/untitled.md").write_text('+++\n+++\nBody.\n')
        self.build()
        output = self.site / "public"
        self.check_landmarks(output)
        for language in ("", "cn", "ja"):
            page = (output / language / "outline/index.html").read_text()
            markup = Markup(page)
            self.assertEqual("".join(markup.title_text).strip(), "Research")
            self.assertEqual(markup.headings, ["h1", "h2", "h3", "h4", "h5", "h6"])
            self.assertEqual(len(markup.nav_names), 2)
            self.assertIn("papers", markup.ids)
            self.assertIn("&lt;h1&gt;Example&lt;/h1&gt;", page)
        talks = Markup((output / "subheadings/index.html").read_text())
        self.assertEqual(talks.headings, ["h1", "h2", "h3"])
        untitled = Markup((output / "untitled/index.html").read_text())
        self.assertEqual("".join(untitled.title_text).strip(), "untitled")

    def test_optional_home_and_section_introductions(self):
        home = self.site / "content/_index.md"
        home.write_text('+++\ntitle = "Overview"\n+++\n')
        self.build()
        output = self.site / "public"
        menu = (output / "index.html").read_text()
        self.assertNotIn("katex/", menu)
        self.assertNotIn("js/content-scroll.js", menu)
        home.write_text(home.read_text() + 'Introductory **math** $x^2$.\n')
        section = self.site / "content/talks"
        section.mkdir(exist_ok=True)
        (section / "_index.md").write_text('+++\ntitle = "Talks"\n+++\nA **series**.\n')
        (section / "first.md").write_text('+++\ntitle = "First talk"\n+++\nBody.\n')
        self.build()
        landing = (output / "index.html").read_text()
        self.assertIn("Introductory <strong>math</strong>", landing)
        self.assertIn("katex/contrib/auto-render.min.js", landing)
        talks = (output / "talks/index.html").read_text()
        self.assertLess(talks.index("A <strong>series</strong>"), talks.index("First talk"))

    def test_legacy_markdown_links_keep_the_subdirectory(self):
        (self.site / "content/older-links.md").write_text(
            '+++\ntitle = "Older examples"\n+++\n# Documents\n\n'
            '[Download](/papers/CV.pdf?edition=2#page=3) [Home](/) [About](/about) '
            '[External](//example.org/file.pdf) [Section](#documents)\n\n'
            '`<a href="/literal">`\n')
        self.build()
        source = (self.site / "public/older-links/index.html").read_text()
        for path in ("papers/CV.pdf?edition=2#page=3", "", "about"):
            self.assertIn('href="https://example.test/subsite/' + path + '"', source)
        self.assertIn('href="//example.org/file.pdf"', source)
        self.assertIn('href="https://example.test/subsite/older-links/#documents"', source)
        self.assertIn('&lt;a href="/literal"&gt;', source)
        self.assertNotIn('subsite/literal', source)

    def test_scroll_script_loads_after_display_math(self):
        # The scroll helper looks for display elements created by KaTeX.
        for suffix in ("", ".cn", ".ja"):
            (self.site / "content" / ("math-fixture" + suffix + ".md")).write_text(
                '+++\ntitle = "Display math"\n+++\n$$x^2$$\n')
        self.build()
        output = self.site / "public"
        base = "https://example.test/subsite/"
        render = base + "katex/contrib/auto-render.min.js"
        scroll = base + "js/content-scroll.js"
        self.assertTrue((output / "js/content-scroll.js").is_file())
        for language in ("", "cn", "ja"):
            with self.subTest(language=language):
                source = (output / language / "math-fixture/index.html").read_text()
                scripts = Markup(source).deferred_scripts
                self.assertEqual(scripts.count(scroll), 1)
                self.assertIn(render, scripts)
                self.assertLess(scripts.index(render), scripts.index(scroll))

    def test_wide_math_and_code_stay_inside_the_column(self):
        # KaTeX creates the display elements in the browser. Check the rules
        # shipped by Zola here, then check actual scrolling in the draft preview.
        self.build()
        css = (self.site / "public/style.css").read_text()
        css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
        rules = {}
        for selectors, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
            declarations = {key.strip(): value.strip()
                            for key, value in re.findall(r"([^:;]+):([^;]+)", body)}
            for selector in selectors.split(","):
                name = " ".join(selector.replace(">", " > ").split())
                rules.setdefault(name, {}).update(declarations)

        # A wide display can otherwise stretch its containing flex item.
        for tag in ("p", "ol", "ul", "details"):
            selector = "#content > " + tag
            self.assertEqual(rules.get(selector, {}).get("max-width"), "100%", selector)
        # Older pages contain long file paths. Wrap inline snippets only.
        self.assertEqual(rules.get("#content code:not(pre code)", {}).get("overflow-wrap"), "anywhere")
        self.assertEqual(rules.get("#content pre", {}).get("overflow-x"), "auto")
        for parent in ("#content", ".inline_expandable-content"):
            selector = parent + " .katex-display"
            self.assertEqual(rules.get(selector, {}).get("overflow-x"), "auto", selector)
            self.assertIn("outline", rules.get(selector + ":focus-visible", {}), selector)

    def test_date_and_missing_optional_metadata(self):
        (self.site / "content/dated-fixture.md").write_text(
            '+++\ntitle = "Dated paper"\ndate = 1997-10-14\n+++\nBody.\n')
        (self.site / "content/plain-fixture.md").write_text('+++\ntitle = "Plain page"\n+++\nBody.\n')
        self.build()
        output = self.site / "public"
        dated = (output / "dated-fixture/index.html").read_text()
        plain = (output / "plain-fixture/index.html").read_text()
        self.assertIn("1997", dated)
        self.assertNotIn("1997", plain)
        self.assertIn("<p>Body.</p>", plain)


if __name__ == "__main__":
    unittest.main(verbosity=2)
