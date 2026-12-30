# Zola 0.23.6 authoring and migration

This branch uses Zola **0.23.6** and Tera 2. Check `zola --version` before developing. CI verifies the official Linux download against its SHA-256 checksum; deployment still occurs only from `main`.

## Content components

The old shortcode calls have been converted to named components. Each disclosure needs an ID unique on that page:

```markdown
{% <expandable id="paper-one-abstract" trigger="Abstract" underline={true}> %}
An abstract with **Markdown** and $x^2$.
{% </expandable> %}

A sentence with {% <inline_expandable id="paper-one-note" trigger="note"> %}
Rich note content, including paragraphs and tables.
{% </inline_expandable> %} continues here.

{{ <toggle text="Show or hide" id="existing-note" /> }}

<div id="existing-note" style="display: none;">

Markdown content.

</div>
```

Use quotes for strings and braces for booleans, arrays, or other expressions. Keep citations, links, mathematics, and disclosure bodies in Markdown. Several `toggle` controls may intentionally share a target ID. Other control IDs must be unique.

## Literal examples

Every content page is processed as a template before Markdown. A code fence alone does not protect template syntax. Wrap examples with `{% raw %}` and `{% endraw %}`:

````markdown
{% raw %}
```markdown
{% <expandable id="example" trigger="Abstract"> %}
Example body.
{% </expandable> %}
```
{% endraw %}
````

## Template maintenance

- Shared macros are now globally registered `site.*` components in `templates/helpers.html`; imports are unnecessary.
- Definitions live in `templates/components/`. They declare implicit `@config` and `@lang` only where needed.
- Navigation looks up default-language pages explicitly, then selects real translation permalinks or falls back to the source page.
- HTML attributes and labels are explicitly escaped because content templating does not automatically escape component output.
- Rich inline notes encode generated newlines as HTML entities so Markdown keeps their triggers inside the surrounding paragraph. The browser decodes the newlines when the inert template is mounted.
- The main heading comes from the title. Existing Markdown outlines starting with `#` shift down one level, preserving heading links. Optional section introductions appear before their page lists.
- `templates/_content-assets.html` loads the shared disclosure controls, local KaTeX and scrolling helper on reading pages. A menu-only homepage can skip them.

## Verification

Run `./test.sh` with Zola 0.23.6 and network access. It checks the production site and a separate draft build under a nested URL, including local files, fragments, control targets, IDs and sitemap entries. The temporary preview records the source file and draft state so the script can follow custom translation paths. If you draft `content/teaching.md`, draft all translated landing pages and course pages as well. Hiding the menu alone keeps direct links available.

The script runs the regression suites, Zola's link checks and a separate check of HTTP and HTTPS links in the generated production HTML, including closed abstracts and notes. In a browser, check both home links on the 404 page under a subdirectory, then check the menus, headings, nested proofs, floating notes and keyboard scrolling in both themes at narrow and desktop widths.

## Rollback

**Only commits built with Zola 0.23.6 are supported rollback targets.** The first commit using 0.23.6 on this branch is the earliest possible target. Keep the migration in place. Earlier commits remain available for reference.

1. Run `git log --first-parent --oneline` on the branch you want to restore. Choose a known-good commit and copy its short ID.
2. Replace `COMMIT` below with that ID. These commands only read the selected commit's build settings and your installed version.

   ```bash
   git show COMMIT:.github/workflows/actions.yml | grep 'ZOLA_VERSION:'
   zola --version
   ```

3. Proceed only if the first command shows `ZOLA_VERSION: 0.23.6` and the second shows `zola 0.23.6`. A missing version fails the check. If there is no eligible earlier commit, fix the current version instead.
4. Restore the desired files on a new branch, keep this policy, and run the [verification checks](#verification). Record the restoration as a new commit so the existing history stays intact.
