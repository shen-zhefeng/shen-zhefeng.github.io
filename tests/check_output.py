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
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids[attrs["id"] or ""] += 1
        for key in ("for", "aria-controls", "aria-describedby", "aria-labelledby"):
            self.references.update((attrs.get(key) or "").split())
        for key in ("href", "src", "data-light-href", "data-dark-href"):
            if attrs.get(key):
                self.links.append(attrs[key])


def default_base(folder):
    # Zola generates this line from the effective URL, including --base-url.
    robots = folder / "robots.txt"
    if robots.is_file():
        for line in robots.read_text(encoding="utf-8").splitlines():
            if line.lower().startswith("sitemap:"):
                return urljoin(line.partition(":")[2].strip(), ".")


def check(folder, base):
    origin = urlsplit(base)
    prefix = unquote(origin.path)
    errors = Counter()
    # Match the exact spelling even on a case-insensitive development Mac.
    # Some hosts treat CV.pdf and cv.pdf as different downloads.
    files = {path.relative_to(folder).as_posix() for path in folder.rglob("*") if path.is_file()}
    pages = {name: Page(folder / name) for name in sorted(files) if name.endswith(".html")}
    if "index.html" not in pages:
        errors["Missing homepage index.html"] += 1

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
    args = parser.parse_args()
    folder = args.folder.resolve()
    if not folder.is_dir():
        parser.error(f"Build folder does not exist: {folder}")
    base = args.base_url or default_base(folder)
    if not base or urlsplit(base).scheme not in ("http", "https") or not urlsplit(base).netloc:
        parser.error("Supply --base-url with the full HTTP(S) URL of this build.")
    return check(folder, base.rstrip("/") + "/")


if __name__ == "__main__":
    raise SystemExit(main())
