---
id: api-render-markdown
title: "API — render-markdown.py"
type: api
status: accepted
owner: "@timianmalloo"
tags: [api, scripts, generated]
links:
  - { to: api-index, rel: refines }
review-by: "2027-03-03"
summary: >-
  Render a human-facing Markdown artifact as a self-contained HTML companion.
---

# `render-markdown.py`

*Generated from `pack/scripts/render-markdown.py` by `tools/build-api-docs.py`. Do not edit by hand — edit the source docstrings and regenerate.*

## Summary

```text
Render a human-facing Markdown artifact as a self-contained HTML companion.
```

## CLI — options

| Option | Help |
|---|---|
| `--force` | overwrite an HTML file this renderer did not write |
| `--output` | _(no help text — coverage gap)_ |
| `--title` | _(no help text — coverage gap)_ |

## Functions

### `render_inline(text)`

**Coverage gap** — no docstring in the source.

### `render_markdown(text)`

**Coverage gap** — no docstring in the source.

### `render_document(source, title=…)`

**Coverage gap** — no docstring in the source.

### `write_atomic(path, content)`

**Coverage gap** — no docstring in the source.

### `write_page(path, content, force)`

False when the file at `path` is not this renderer's. Without `force` the page is created exclusively, or
rewritten through the one handle that its mark was read from, so a file that takes the name meanwhile is not
written. That rewrite is not atomic: a run that is stopped inside it leaves a part page; run it again.

## Coverage

- Public functions: **5** · documented: **1** (**20%**)
- Undocumented (recorded, not invented): `render_inline`, `render_markdown`, `render_document`, `write_atomic`
