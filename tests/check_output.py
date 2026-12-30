#!/usr/bin/env python3
"""Read-only local checks for this site's generated HTML and sitemap.

Run after a production build: python3 tests/check_output.py public
Override the base URL for a nested build if needed:
    python3 tests/check_output.py public --base-url https://example.edu/people/lee/
No network requests, writes, configuration changes or third-party packages.
"""

import argparse
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote, urljoin, urlsplit
from xml.etree import ElementTree


class Page(HTMLParser):
    """Include the inert note templates because this site mounts them on load."""

    def __init__(self, path):
        super().__init__()
        self.ids = Counter()
        self.references = set()
        self.links = []
        self.anchors = []
        self.in_head = False
        self.source = None
        self.draft = False
        self.home_language = None
        self.languages = set()
        self.skip_prefixes = []
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "head":
            self.in_head = True
        if self.in_head and tag == "meta":
            name, value = attrs.get("name"), attrs.get("content")
            if name == "sam-check-page":
                self.source = value
                self.draft = attrs.get("data-draft") == "true"
            elif name == "sam-check-home":
                self.home_language = value
            elif name == "sam-check-language":
                self.languages.add(value)
            elif name == "sam-check-skip" and value:
                self.skip_prefixes.append(value)
        if tag in ("a", "area") and attrs.get("href"):
            self.anchors.append(attrs["href"])
        if "id" in attrs:
            self.ids[attrs["id"] or ""] += 1
        for key in ("for", "aria-controls", "aria-describedby", "aria-labelledby"):
            self.references.update((attrs.get(key) or "").split())
        for key in ("href", "src", "data-light-href", "data-dark-href"):
            if attrs.get(key):
                self.links.append(attrs[key])

    def handle_endtag(self, tag):
        if tag == "head":
            self.in_head = False


def default_base(folder):
    # Zola generates this line from the effective URL, including --base-url.
    robots = folder / "robots.txt"
    if robots.is_file():
        for line in robots.read_text(encoding="utf-8").splitlines():
            if line.lower().startswith("sitemap:"):
                return urljoin(line.partition(":")[2].strip(), ".")


def check_release(pages, production, errors):
    """Compare Zola's actual draft paths with the files ready to publish."""
    home = pages.get("index.html")
    if not home or not home.home_language:
        errors["Missing test metadata in the temporary preview"] += 1
        return
    published = {p.relative_to(production).as_posix() for p in production.rglob("*.html") if p.is_file()}
    for language in home.languages - {home.home_language}:
        name = f"{language}/index.html"
        if name not in published or name not in pages:
            errors[f"Missing configured homepage: {name}"] += 1

    # A missing translation is fine. A supplied translation must be present
    # at its own slug or path, which Zola may have transliterated.
    by_source = {page.source: (name, page) for name, page in pages.items() if page.source}
    content = production.parent / "content"
    expected = set()
    for stem in ("about", "research", "more", "teaching"):
        expected.add(stem + ".md")
        expected.update(f"{stem}.{code}.md" for code in home.languages)
    for path in (content / "teaching").rglob("*.md"):
        # Structural section files with render = false have no URL.
        if not path.name.startswith("_index."):
            expected.add(path.relative_to(content).as_posix())
    for source in expected - by_source.keys():
        if (content / source).is_file():
            errors[f"Missing preview for content/{source}"] += 1

    # Hiding a menu alone is allowed. Drafting the default landing page means
    # the whole Teaching section should disappear, even at custom URLs.
    withdraw = "teaching.md" in by_source and by_source["teaching.md"][1].draft
    for source, (name, page) in by_source.items():
        teaching = source.startswith(("teaching.", "teaching/"))
        if page.draft and name in published:
            errors[f"Draft content/{source} found in production: {name}"] += 1
        elif withdraw and teaching:
            # Zola can already exclude a course through a drafted section.
            if name in published:
                errors[f"Teaching is still public at {name}. Set draft = true in content/{source}"] += 1
        elif not page.draft and name not in published and source in expected:
            errors[f"Missing production file for content/{source}: {name}"] += 1


def check(folder, base, production=None):
    origin = urlsplit(base)
    prefix = unquote(origin.path)
    errors = Counter()
    # Match the exact spelling even on a case-insensitive development Mac.
    # Some hosts treat CV.pdf and cv.pdf as different downloads.
    files = {path.relative_to(folder).as_posix() for path in folder.rglob("*") if path.is_file()}
    pages = {name: Page(folder / name) for name in sorted(files) if name.endswith(".html")}
    if "index.html" not in pages:
        errors["Missing homepage index.html"] += 1
    if production is not None:
        check_release(pages, production, errors)

    def destination(source, link, sitemap=False):
        url = urlsplit(urljoin(urljoin(base, quote(source)), link))
        if (url.scheme, url.netloc.lower()) != (origin.scheme, origin.netloc.lower()):
            if sitemap:
                errors[f"{source} lists a different site: {link}"] += 1
            return
        path = unquote(url.path)
        if not path.startswith(prefix):
            errors[f"{source} links outside {prefix}: {path}"] += 1
            return
        # Strip the site's own prefix, leaving an output-relative file name.
        # Resolve directories with or without a trailing slash as index.html.
        name = path[len(prefix):]
        if path.endswith("/"):
            name += "index.html"
        elif name + "/index.html" in files:
            name += "/index.html"
        if name not in files:
            errors[f"{source} points to a missing file: {name}"] += 1
        elif name in pages and url.fragment:
            fragment = unquote(url.fragment).split(":~:text=")[0]
            if fragment and fragment.lower() != "top" and fragment not in pages[name].ids:
                errors[f"{source} points to a missing anchor: {name}#{fragment}"] += 1

    for name, page in pages.items():
        if production is None and (page.source or page.home_language or page.languages or page.skip_prefixes):
            errors[f"Test metadata in production: {name}"] += 1
        for value, count in page.ids.items():
            if count > 1 or not value or any(c.isspace() for c in value):
                errors[f"{name} has a repeated or invalid ID {value!r} ({count} uses)"] += 1
        for value in sorted(page.references - page.ids.keys()):
            errors[f"{name} refers to missing control target {value!r}"] += 1
        for link in page.links:
            destination(name, link)

    try:
        locations = ElementTree.parse(folder / "sitemap.xml").findall(".//{*}loc")
        if not locations:
            errors["Empty sitemap.xml"] += 1
        for item in locations:
            link = (item.text or "").strip()
            if not urlsplit(link).netloc or not urlsplit(link).scheme:
                errors[f"sitemap.xml has an empty or relative URL {link!r}"] += 1
            else:
                destination("sitemap.xml", link, sitemap=True)
    except (OSError, ElementTree.ParseError) as error:
        errors[f"Cannot read sitemap.xml: {error}"] += 1

    print(f"Checked {len(pages)} HTML files at {base}")
    for message, count in sorted(errors.items()):
        print(f"- {message}" + (f" ({count} occurrences)" if count > 1 else ""))
    print(f"{sum(errors.values())} issue(s) found.")
    return int(bool(errors))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=Path("public"))
    parser.add_argument("--base-url", help="The complete site URL including any subdirectory")
    parser.add_argument("--production", type=Path, help="Compare the test preview with this production build")
    args = parser.parse_args()
    folder = args.folder.resolve()
    if not folder.is_dir():
        parser.error(f"Build folder does not exist: {folder}")
    base = args.base_url or default_base(folder)
    if not base or urlsplit(base).scheme not in ("http", "https") or not urlsplit(base).netloc:
        parser.error("Supply --base-url with the full HTTP(S) URL of this build.")
    return check(folder, base.rstrip("/") + "/", args.production)


if __name__ == "__main__":
    raise SystemExit(main())
