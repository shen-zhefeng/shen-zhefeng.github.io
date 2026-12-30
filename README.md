# zola-sam modified — Academic Personal Website Template

A Zola template for academic personal websites, modified from [zola-sam](https://github.com/janbaudisch/zola-sam) (a Zola port of [hugo-theme-sam](https://github.com/victoriadrake/hugo-theme-sam)).

Developed using [OpenCode](https://opencode.ai/) with [DeepSeek](https://www.deepseek.com/) models and [Codex](https://openai.com/codex/) with [GPT](https://chatgpt.com/) models.

## Features

- **Dark & light mode** — auto-detects OS preference, manual 3-click override on the splash page
- **KaTeX math rendering** — self-hosted, with inline math and horizontal scrolling for wide display equations
- **Multilingual** — EN, CN, JA with automatic language buttons
- **Expandable blocks** — collapsible content for paper abstracts, course details
- **Syntax highlighting** — VSCode-style `dark-plus` theme (Giallo)
- **Custom components** — 3 types: expandable, inline_expandable, toggle (plus native `<details>`)
- **Google Analytics** — built-in, disabled by default
- **Responsive** — mobile-friendly with proper spacing

## Quick Start

### Prerequisites

Use [Zola](https://getzola.org) **0.23.6**, the version used by this template and CI. This version uses Tera 2 components.

```bash
brew install zola      # macOS
zola --version         # Check the installed version before building
```

Check `zola --version`. To match CI, download the appropriate archive from the [Zola 0.23.6 release](https://github.com/getzola/zola/releases/tag/v0.23.6), extract it, and use that `zola` executable. On macOS, choose `aarch64-apple-darwin` for Apple Silicon or `x86_64-apple-darwin` for Intel. You can run it by its full path, such as `/path/to/zola serve`; when running the regression suites, place its directory first in `PATH` so they use the same version.

### Clone and Run

Clone the released template from the `main` branch.

```bash
git clone --branch main https://github.com/shen-zhefeng/shen-zhefeng.github.io.git my-site
cd my-site
zola serve             # preview at http://127.0.0.1:1111
```

Open the preview address in your browser. Keep the terminal running while editing; Zola rebuilds the preview when you save a file. Press **Ctrl+C** to stop it. To include the hidden feature-reference page, run `zola serve --drafts` instead and visit `http://127.0.0.1:1111/test/`.

### Build

```bash
zola build             # output to public/
```

The `public/` directory is a complete static site. Deploy it to any web server (GitHub Pages, university Apache/Nginx, Netlify, Cloudflare Pages, etc.).

## Configuration

Edit the existing settings in `config.toml`. TOML groups settings under headings such as `[extra]`; do not add a second copy of an existing heading or assign the same setting twice in one group.

### Basic Info

```toml
base_url = "https://yourname.github.io/"
title = "Your Name"
```

### Menu

```toml
[extra]
sam_menu = [
    { text = "Name", translation_key = "menu_name", page = "about.md", link = "/about" },
    { text = "Research", translation_key = "menu_research", page = "research.md", link = "/research" },
    { text = "Teaching", translation_key = "menu_teaching", page = "teaching.md", link = "/teaching" },
    { text = "CV", translation_key = "menu_cv", link = "/sample.pdf" },
    { text = "More", translation_key = "menu_more", page = "more.md", link = "/more" }
]
```

- `text` is the label to use when no translation is configured.
- `translation_key` is optional. Keep this stable when editing a label, and edit its wording in the English `[translations]`, Chinese `[languages.cn.translations]`, and Japanese `[languages.ja.translations]` groups. A missing key falls back to `text`.
- `page` is an optional path relative to `content/`, using the English filename. It lets the menu follow the reader's language when a translation exists; otherwise the English page is used. Use a section's `_index.md` filename for a section.
- Use `link` alone for PDFs and external websites. The menu automatically adds the deployment subdirectory to a path such as `/sample.pdf`. If you also specify `page`, that file must exist and be published for production builds.

To put your name on the homepage and bottom menu, change `menu_name` in the three translation groups. Keep `translation_key = "menu_name"` in the menu entry. The navigation tests have their own sample names, so you can personalize these labels freely.

For a label that stays the same in every language, add an entry such as `{ text = "Publications", page = "research.md", link = "/research" }`. No new translation key is required.

### Multilingual

Set `default_language = "en"`. Translate pages by creating `.cn.md` or `.ja.md` versions beside the English file, such as `about.cn.md` and `about.ja.md`. Add `multilingual = true` to each language version's frontmatter to generate buttons for its available translations:

```toml
+++
title = "About"
[extra]
multilingual = true
+++
```

Only existing translations appear, and the current language is excluded. Links use the generated page addresses, including nested directories, custom paths, and a deployment subdirectory. The translated home and bottom menus stay in the selected language when a destination has a translation; untranslated menu destinations fall back to English.

You can omit `content/about.ja.md` until you have a Japanese biography. To publish it at `/ja/profile/` later, put `slug = "profile"` below the opening `+++` in that file. The menu and `./test.sh` follow the address Zola generates.

The Research page includes English, Chinese, and Japanese versions (`research.md`, `research.cn.md`, and `research.ja.md`). Each version links to the other two languages and contains the same publication examples. Edit the translated files alongside the English page when customizing your research content.

For granular control over which languages appear, use `lang_links`. Choose **one** assignment; the commented lines below are alternatives:

```toml
[extra]
lang_links = [{ code = "cn" }]                    # Only CN button, default text "中文"
# lang_links = [{ code = "cn", text = "中文版" }]  # Custom text override
# lang_links = [{ code = "cn" }, { code = "ja" }] # CN + JA, both defaults
```

Without a `path`, an entry links to an existing translation and is omitted if that translation is missing. An explicit `path` is used as supplied. For a page on another site, use its full address, such as `path = "https://example.edu/about/"`. For a translation on this site, omit `path` so it follows the deployment folder automatically. Custom entries appear in the supplied order, so avoid listing the current language.

Customize language button text in the existing `[translations]`, `[languages.cn.translations]`, and `[languages.ja.translations]` groups:

```toml
[translations]
lang_en = "English"
lang_cn = "中文"
lang_ja = "日本語"
```

### Teaching Toggle

1. To hide Teaching from the menus, set `hide_teaching = true` in `[extra]` in `config.toml`. Readers with a direct link can still visit the pages.
2. To remove Teaching from the published site too, keep the menu hidden and put `draft = true` just below the opening `+++` in each of these files.
   - The main landing page, `content/teaching.md`.
   - Every translated landing page you created, such as `content/teaching.cn.md` or `content/teaching.ja.md`.
   - Every course and course translation under `content/teaching/`, plus `content/teaching/_index.cn.md`.

Keep `content/teaching/_index.md` unchanged. It groups courses and already has `render = false`. The similarly named `_index.cn.md` and `teaching.cn.md` are separate files. Drafting one does not draft the other.

Run `./test.sh` before publishing. If `content/teaching.md` is a draft and a translated page or course remains public, the error gives its source file and public path. Preview drafts with `zola serve --drafts`. To restore Teaching, remove the draft flags and set `hide_teaching = false`.

The Chinese Teaching menu leads to the English landing page until you add `content/teaching.cn.md`. The organizational section `content/teaching/_index.cn.md` has `render = false` and `hidden = true` so it cannot produce an empty page or menu entry. Keep these settings when adding the translated landing page.

### Light and Dark Mode

By default, the site follows your operating system's light/dark preference. On the homepage, click an empty area three times quickly to cycle **default → light → dark → default**. The saved choice applies across pages and visits. Returning to the default removes the saved override.

The third click also clears any text selection, so nearby menu text does not stay highlighted. A highlight may briefly appear during the earlier clicks. Ordinary drag and double-click text selection still work.

These settings belong in `[extra]`:

```toml
always_dark = false           # true makes dark the default, ignoring the OS preference
triple_click = true           # allow the homepage gesture and saved manual choices
light_mode_transition = true  # smooth fade only; false makes changes instant
light_mode_style = "grey"     # "grey" or "blue" links in light mode
```

| `always_dark` | `triple_click` | Appearance |
|---|---|---|
| `false` | `true` | Follow the OS; allow saved light/dark overrides (the defaults). |
| `false` | `false` | Follow the OS; disable the gesture and ignore saved overrides. |
| `true` | `true` | Start in dark mode; allow saved light/dark overrides. |
| `true` | `false` | Stay in dark mode; disable the gesture and ignore saved overrides. |

`always_dark = true` changes the default appearance; a manual light choice still applies when `triple_click` is enabled. To keep the site dark for everyone, combine `always_dark = true` with `triple_click = false`. The transition setting only controls the fade, not which modes are available.

The favicon follows the site's appearance: `static/faviconwhite.ico` is used in light mode and `static/faviconblack.ico` in dark mode, including saved manual choices. Both are solid-color squares, so a white icon may be hard to see against a light browser tab (and a black icon against a dark tab). The browser controls the tab color independently of the webpage.

### Google Analytics

Tracking is disabled by default. In `[extra]`, uncomment the following setting and replace the example ID to enable it:

```toml
# google_analytics = "G-XXXXXXXXXX"    # Uncomment and set your ID
```

### Footer

```toml
[extra.sam_footer]
update_time = true                 # Show the date the site was built
text = { en = "Under construction.", cn = "网站建设中。", ja = "サイト準備中。" }
```

The `text` table is the current setting. Edit its English (`en`), Chinese (`cn`), and Japanese (`ja`) messages in `config.toml` to change the footer. If a page's language is missing from the table, the English text is used. Replace the whole `text` line with `text = ""` to remove the message, or with `text = "Your message"` to show the same text in every language. The date shows when Zola built the site.

## Customizing the Appearance

The files in `sass/` control how the site looks. Zola combines and compiles them into the CSS stylesheets that browsers read. Files whose names begin with `_` are **partials**: they contribute to `style.css` through imports in `style.sass`, rather than producing their own stylesheets. `fonts.scss` produces a separate `fonts.css` for loading the bundled font.

Choose the file for the part of the page you want to change:

| File in `sass/` | What it controls |
|---|---|
| `style.sass` | The list of imports, in the order they are applied |
| `_theme.sass` | Font and spacing settings, plus the dark/light color palettes |
| `_mixins.sass` | Shared style helpers used by several parts of the site |
| `_base.sass` | Browser defaults, the page body, basic text, links, buttons, and horizontal rules |
| `_layout.sass` | Content widths, the homepage, titles, menus, language links, the footer, and alignment helpers |
| `_content.sass` | Paragraphs, quotes, display equations, tables, code and syntax highlighting, images, and galleries |
| `_disclosures.sass` | Expandable blocks, floating inline notes, toggles, native details, and their spacing in lists |
| `fonts.scss` | The bundled Didact Gothic font file and its loading behavior |

For example, change the content column width in `_layout.sass`, table cell spacing in `_content.sass`, or expandable button styling in `_disclosures.sass`. To choose the existing light/dark options, use `config.toml` as described above; edit `_theme.sass` when you want to change the actual colors or shared font settings.

The page title supplies the main heading (`h1`) at 32px in Didact Gothic Regular. On a new page start the body with `## Main section`, then use `### Subsection`. Existing pages starting with `#` also work. The template places those headings one level below the title and preserves their anchor links. The original Markdown sizes for `#` through `####` remain 28px, 24px, 20px and 18px.

Bulleted and numbered lists use 16px at the first level, 15px at the second, and 14px from the third level onward. Text and links stay readable in nested lists.

All heading levels have 16px of space above and below, controlled in `_base.sass` and `_content.sass`. Horizontal rules have 8px above and below, set by the `skinny-hr` helper in `_mixins.sass`. These spaces add together when a heading follows a rule. The language links and content area have no extra gap between them beyond line spacing and the rule's top margin.

The `.sass` files use indentation to group rules, so preserve the surrounding indentation when editing. Comments explain which visual element each section affects, and rules for small screens stay beside the feature they adjust. Keep the import order in `style.sass`. Shared settings and helpers come first, followed by basic styles, content, layout, and disclosures. Changing this order can change which style takes precedence.

Run `zola serve --drafts` while editing to preview your changes, including the examples at `/test/`. Edit the source files in `sass/`; generated files in `public/` are replaced during a build. Check both themes and a narrow browser window after changing styles.

## Content Pages

Edit these Markdown files in `content/` to customize the site.

| File | Purpose |
|---|---|
| `about.md`, `about.cn.md`, `about.ja.md` | Replace the template introduction with your bio, contact details, and links |
| `research.md`, `research.cn.md`, `research.ja.md` | Research interests and publications with expandable abstracts in EN/CN/JA |
| `teaching.md` | Course schedule, office hours |
| `teaching/_index.md` | Groups course pages into a section; `render = false` keeps the landing page in `teaching.md` |
| `teaching/_index.cn.md` | Non-rendered Chinese section for organizing courses |
| `more.md` | Template feature reference |

Zola creates the three homepages from `config.toml` without any root `_index` files. To put an introduction above the menu, add `content/_index.md` with frontmatter and a short paragraph. Use `_index.cn.md` or `_index.ja.md` for the other languages. In a rendered section such as `content/talks/_index.md`, the introduction appears before the list of pages. Menu-only homepages skip the math and reading scripts.

For your CV, put a file such as `cv.pdf` in `static/` and change the CV menu link to `/cv.pdf`. Match the capitalization exactly. You can also create a page called `content/cv.md` and set `page = "cv.md"` in the menu entry. The supplied examples also use `static/sample.pdf`, so keep that file until you replace their links.

Reference pages:

- `content/test.md` — exhaustive hidden reference (draft). Preview with `zola serve --drafts`
- `content/more.md` — public quick reference. 1-2 examples per feature.

To create a page, save a file such as `content/talks.md`:

```markdown
+++
title = "Talks"
+++

## Upcoming talks

Write **bold**, *italic*, or `inline code`.

- [Research page](@/research.md)
- [External website](https://example.com)
- <a href="{{ get_url(path='sample.pdf') }}">Download a PDF</a>

---

The three dashes above create a horizontal rule.
```

The `+++` lines enclose the page settings, called *frontmatter*. The remaining text is Markdown. Use `draft = true` in frontmatter while a page is unfinished. When you publish the page, you can add it to `sam_menu`.

Use `@/` links for other content files so Zola can check the destination. For downloads, give [Zola's `get_url` function](https://www.getzola.org/documentation/templates/overview/#get-url) the path inside `static/`. For example, with `base_url = "https://example.edu/people/lee/"`, the download above links to `https://example.edu/people/lee/sample.pdf`. For older pages the template also resolves standard Markdown links beginning with a single slash inside the site folder.

Older Markdown links such as `[CV](/sample.pdf)` also stay inside the site’s deployment folder. For a link to another site, include the full address, such as `https://example.edu/cv.pdf`.

On ordinary pages, use the HTML link shown above. Zola can treat a generated URL in a Markdown link as an external site and try to fetch the file before you publish it.

Leave a blank line between paragraphs, including inside expandable blocks. For multiple paragraphs in a blockquote, put a line containing just `>` between them. Nested lists and language links stay readable without progressively fading; links inside styled details and blockquotes use colors suited to their backgrounds.

### Tables

Write tables using vertical bars between cells and a separator below the header:

```markdown
| Semester | Course |
|---|---|
| Spring | Number Theory |
```

Tables wider than their available space scroll sideways within the page, including inside expandable content and inline notes. Authors do not need to add extra markup. The Test page includes deliberately wide examples for checking small screens.

To scroll with the keyboard, press Tab until the wide table has a visible outline, then use the Left and Right Arrow keys. Tables that already fit do not add an extra Tab stop. Scrolling or clicking inside a table keeps its surrounding expandable box open; links in the table still work normally.

## Components

Zola 0.23 uses Tera components instead of the old shortcode syntax. Definitions live in `templates/components/`; shared page helpers live in `templates/helpers.html`. Block components open with a named tag and close with the same name. Self-closing components use the expression syntax shown below. Strings use quotes; booleans and arrays use braces.

Give each `expandable` and `inline_expandable` a unique `id` on its page. Use a descriptive value such as `paper-one-abstract`; reuse it only when a `toggle` intentionally controls the same target. Automatic shortcode counters no longer exist. IDs connect labels, buttons, and content for keyboard and screen-reader access.

Markdown pages are now also templates. To display component syntax literally, wrap the example (including its code fence) in a Tera raw block. The draft Test page demonstrates this. See [ZOLA-MIGRATION.md](ZOLA-MIGRATION.md) for the conversion rules.

### Expandable (block toggle)

```markdown
{% <expandable id="shortcode-expandable-2" trigger="Click to show abstract"> %}
Hidden content with **Markdown**.
{% </expandable> %}
```

Parameters: `id` (required, unique on the page), `trigger` (required), `header` (line above trigger), `underline` (false = no underline).

Click the trigger or ordinary text to close an abstract. You can select text, follow a link, scroll a wide example or open a nested proof without closing the outer abstract. Closing an abstract dismisses any floating note attached to it.

### Native `<details>`

```markdown
<details>
<summary>Click to expand</summary>

Hidden content with **Markdown**.

</details>
```

Keep blank lines around the Markdown body. For a themed border and content background, add `class="expand-box"` to `<details>` and wrap the body in `<div class="expand-content">`, again with blank lines before and after the Markdown text. Working examples are on the More and Test pages.

### Inline Expandable (popover)

```markdown
Text with {% <inline_expandable id="shortcode-inline-expandable-1" trigger="note"> %} extra info. {% </inline_expandable> %}
```

The note supports Markdown, including emphasis, links, paragraphs and lists. The trigger stays in the surrounding sentence and the note opens above the page content. Click its trigger or plain text to close it. Escape closes the innermost note and returns focus to its trigger. For content that should expand in the page layout, use `expandable` or native `<details>`.

### Toggle an existing block

```markdown
{{ <toggle text="Show or hide the note" id="my-note" /> }}

<div id="my-note" style="display: none;">

A separate note with **Markdown**.

</div>
```

The `id` must match the target block and be unique on that page. Several triggers can share the same target. The trigger looks like a regular link but shows or hides content instead of navigating. Click it, or focus it with Tab and press Enter or Space, to change the content's visibility.

## Math (KaTeX)

Use `$...$` for a formula inside a sentence. For a longer equation, put `$$...$$` in its own paragraph with a blank line on each side. Write `\_` for a subscript so Markdown leaves it for KaTeX.

```markdown
For $\Re(s)>1$, the Euler product converges absolutely.

$$\zeta(s)=\sum\_{n=1}^{\infty}\frac{1}{n^s}=\prod\_{p\ \mathrm{prime}}\left(1-\frac{1}{p^s}\right)^{-1}$$
```

Wide display equations scroll sideways at their normal font size. Swipe across the equation on a phone or scroll horizontally with a trackpad. With a keyboard, press **Tab** until an outline appears around the equation, then use **←** and **→** to read it. Press **Tab** again to move on. The surrounding page stays in place.

Only visible equations that are wider than their available space add a Tab stop. If you widen the window until an equation fits, the extra stop disappears. Inline math stays in the sentence. Scrolling or clicking a wide equation inside an abstract keeps it open. Press **Escape** to dismiss a floating note.

The same Markdown works inside lists, quotations, expandable abstracts and floating notes. No extra wrapper is needed. Custom macros such as `\GL` in `$\GL\_n(\mathbb{A}\_\mathbb{Q})$` are defined in `templates/_content-assets.html`. Look for the `macros` setting inside `renderMathInElement`.

## Development

**Rollback policy.** Only revisions built with Zola 0.23.6 are supported. [Check the target commit](ZOLA-MIGRATION.md#rollback) before restoring files.

```bash
zola serve           # live preview (http://127.0.0.1:1111)
zola build           # production build
zola check           # check internal and external links (requires network)
./test.sh            # production/draft builds, regression tests, and links
```

The smoke test requires Zola 0.23.6 and Python 3 (`python3`). It builds the production site in `public/`, compiles drafts in a separate temporary directory, and checks that the hidden `/test/` reference page is absent from production and present in the draft build. Temporary drafts are removed even if a check fails. All Python regression suites named `tests/test_*.py` run automatically, followed by the internal/external link check. Only publish `public/` after the entire script succeeds.

The navigation and theme tests use temporary pages with their own menu labels and translations. The script separately checks your configured homepages and follows the actual addresses of translated pages and courses. The 404 page's home links work whether or not `base_url` ends in a slash. Other checks cover the four `always_dark`/`triple_click` combinations, unique disclosure controls, sitemap destinations and sample downloads under a deployment subdirectory, missing pages, drafts in production, failing tests, and cleanup after failures.

The script checks your actual production files and a separate draft preview built under a sample university folder. It checks local links, downloads, images, scripts, fragments, unique IDs, control targets and sitemap destinations. A missing CV stops the build before deployment. An error names the referring HTML page and the file or target to fix. For a local recheck after `zola build`, run `python3 tests/check_output.py public`. The checker reads the site address from the generated `robots.txt`.

After `zola check`, the script checks external HTTP and HTTPS links in the generated production pages, including HTML links and those inside closed abstracts and floating notes. It checks each address once across pages, keeps query strings and ignores fragments such as `#page=2`. A missing paper reports HTTP 404, the URL and the pages that link to it. Temporary network and server errors get one retry. If they persist, check your connection and the destination, then rerun the script.

For an offline internal-link check, use `zola check --skip-external-links`. This does not replace the full network-enabled check before merging. A connection failure in a restricted environment does not by itself mean the remote page is broken.

The valid Codex destination at `https://openai.com/codex/` returns HTTP 403 to GitHub's automated link checker. Its URL prefix is therefore excluded through `[link_checker].skip_prefixes` in `config.toml`; check this destination manually when editing its links. Other external links still fail validation on errors.

The CI workflow (`.github/workflows/actions.yml`) runs this same script in a **validation job** with read-only repository permission. Zola is installed on the runner at version 0.23.6, with its download verified against a recorded SHA-256 checksum. The validated `public/` directory is saved as an artifact (a downloadable bundle of build output), retained for one day.

A separate **deployment job** runs only after validation succeeds, and only for pushes to `main` or manual workflow runs on `main`. It downloads the validated production artifact and uses `peaceiris/actions-gh-pages` to publish it to `gh-pages`, without rebuilding. Only this job has permission to write repository contents. GitHub Pages should remain configured to **Deploy from a branch → gh-pages → /(root)**. Pull requests to `main` and manual runs on other branches validate only. New runs cancel older runs for the same branch to avoid overlapping deployments. Pull request runs are kept separate from `main`.

Every action is pinned to a full commit SHA, with its release version in a nearby comment. When updating an action, verify the new commit against its official repository and update both the SHA and version comment. When updating Zola, update both `ZOLA_VERSION` and the Linux archive's `ZOLA_SHA256` in the workflow, then run the smoke test before publishing.

After changing templates, components, or styles, also check the browser: mouse and keyboard operation, a narrow or short window, both light and dark mode, and translated pages. The Test page includes long notes and shared toggle targets for these checks. Verify that separate paragraphs remain separate, language and nested-list links remain readable, and links in styled details and blockquotes stay visible at rest, on hover, and with keyboard focus. Scroll the wide tables to their last column using both a pointer and the keyboard; the page should not move sideways, and the long inline note should remain vertically scrollable.

For display math, run `zola serve --drafts` and open [Wide display equations](http://127.0.0.1:1111/test/#wide-display-equations). At phone width, use Tab to reach the Euler product. Check that Tab skips the short equations above it. Use the arrow keys to reach the last factor and return to the first. Check that tall symbols remain visible and the page stays still. Repeat inside the collapsible section. Each wide equation and table should scroll independently. Close the section or widen the window and check that hidden or fitting items no longer take a Tab stop.

On the same page, open [A proof inside an abstract](http://127.0.0.1:1111/test/#a-proof-inside-an-abstract). Try the proof, example, note and link with a mouse and keyboard. Select a few words to copy. The abstract should stay open until you click plain text or its trigger. Check that only wide code samples receive keyboard focus and that the arrow keys scroll the sample. In a screen reader's heading list, look for the page title followed by the sections. The site and language menus should be separate navigation landmarks.

## Modifications from Original zola-sam

Key changes:

- Dark theme (`#111` background), light mode via CSS custom properties, 3-click toggle on splash page
- Zola 0.22 Giallo syntax highlighting (`dark-plus` theme) with line number CSS
- Sass grouped by visual responsibility, with a short import list and comments explaining where to customize each feature
- KaTeX self-hosted with custom macros
- 3 disclosure components (expandable, inline_expandable, toggle) and native `<details>`
- Multilingual support (EN/CN/JA) with auto language buttons and manual `lang_links` override
- Teaching toggle (`hide_teaching`) to hide the Teaching section
- Footer "Last updated:" date with i18n date format
- CI/CD for GitHub Pages deploy with PR link check
- Content pages resize smoothly: at the default font size, narrow screens keep 16px side gutters, tablets use a 576px text column when space permits, and windows 1280px or wider retain a 45% column capped at 800px. The homepage keeps its separate layout.
- Google Analytics support (disabled by default)
- Test page (`content/test.md`, draft) — exhaustive reference for all features

## License

**AGPL-3.0** — inherited from [zola-sam](https://github.com/janbaudisch/zola-sam) by Jan Baudisch, a Zola port of [hugo-theme-sam](https://github.com/victoriadrake/hugo-theme-sam) (Apache-2.0) by Victoria Drake.

When redistributing: keep the same license, preserve copyright notices, and document your changes. See `LICENSE` for the full text.
