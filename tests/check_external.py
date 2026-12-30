#!/usr/bin/env python3
"""Check external links in the HTML readers receive, including closed notes.

test.sh supplies the temporary homepage so both checkers use the same
[link_checker].skip_prefixes from config.toml. Local links stay offline.
"""

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urljoin, urlsplit
from urllib.request import Request, urlopen

from check_output import Page, default_base


def external_links(folder, base, skip_prefixes):
    """Deduplicate by request URL, keeping query strings and referring files."""
    origin = urlsplit(base)
    references = defaultdict(set)
    for path in sorted(folder.rglob("*.html")):
        for href in Page(path).anchors:
            url = urlsplit(urljoin(base, href.strip()))
            if url.scheme not in ("http", "https"):
                continue
            if (url.scheme, url.netloc.lower()) == (origin.scheme, origin.netloc.lower()):
                continue
            address = url._replace(fragment="").geturl()
            if not address.startswith(tuple(skip_prefixes)):
                references[address].add(path.relative_to(folder).as_posix())
    return references


def probe(address):
    """Use GET because some paper repositories reject HEAD. Close at headers."""
    parts = urlsplit(address)
    try:
        host = parts.netloc.encode("idna").decode("ascii")
        # Percent-encode Unicode paths without escaping an existing %20 twice.
        safe = "/%:@!$&'()*+,;="
        url = parts._replace(netloc=host, path=quote(parts.path, safe=safe),
                             query=quote(parts.query, safe=safe + "?")).geturl()
        request = Request(url, headers={"User-Agent": "ZolaSiteLinkCheck/1.0"})
    except ValueError as error:
        return f"Invalid URL: {error}"
    for attempt in range(2):
        try:
            with urlopen(request, timeout=12) as response:
                return None if 200 <= response.status < 300 else f"HTTP {response.status}"
        except HTTPError as error:
            error.close()
            message = f"HTTP {error.code}"
            if error.code not in (408, 429) and error.code < 500:
                return message
        except (URLError, OSError, HTTPException) as error:
            message = f"Network error: {error}"
        except ValueError as error:
            return f"Invalid URL: {error}"
        if attempt == 0:
            time.sleep(1)
    return message + " (after two attempts)"


def check(folder, preview_home):
    home = Page(preview_home)
    base = default_base(folder)
    if not base or not home.home_language:
        print("Missing production base URL or temporary preview settings.")
        return 1
    links = external_links(folder, base, home.skip_prefixes)
    errors = 0
    with ThreadPoolExecutor(max_workers=4) as pool:
        for address, error in zip(links, pool.map(probe, links)):
            if error:
                errors += 1
                print(f"- {error} for {address} in {', '.join(sorted(links[address]))}")
    print(f"Checked {len(links)} distinct external links in the published HTML. {errors} failed.")
    return int(bool(errors))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("preview_home", type=Path)
    options = parser.parse_args()
    raise SystemExit(check(options.folder, options.preview_home))
