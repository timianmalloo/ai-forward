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

### `write_atomic(path, content, still=…)`

False, and nothing replaced, when `still()` is false after the content is staged beside `path`.

### `write_page(path, content, force)`

False when the file at `path` is not this renderer's. Without `force` a new page is created exclusively. A page
that carries the mark is replaced by a staged sibling after its mark is read once more. There is no lock: a second
writer within the instant between that read and the replace is overwritten.

## Coverage

- Public functions: **5** · documented: **2** (**40%**)
- Undocumented (recorded, not invented): `render_inline`, `render_markdown`, `render_document`
