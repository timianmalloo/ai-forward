---
id: api-harness-eval
title: "API — harness-eval.py"
type: api
status: accepted
owner: "@timianmalloo"
tags: [api, scripts, generated]
links:
  - { to: api-index, rel: refines }
review-by: "2027-03-03"
summary: >-
  harness-eval.py - live conformance evals for the coding harnesses the pack runs on (stdlib only).
---

# `harness-eval.py`

*Generated from `pack/scripts/harness-eval.py` by `tools/build-api-docs.py`. Do not edit by hand — edit the source docstrings and regenerate.*

## Summary

```text
harness-eval.py - live conformance evals for the coding harnesses the pack runs on (stdlib only).

A pack control works only while the host still behaves as it did when the control was written. Hosts
change on their own schedule: on 2026-12-30 Antigravity 1.6.5 had renamed every file tool our matchers
named, and Copilot CLI 1.0.98 ignored the deny reply our ownership hook sends, while every offline
test stayed green (they replay recorded payloads). This script asks the installed host itself.

Two short live sessions per harness, in throwaway fixture repositories with random canary values:
  reach   no tools; the model lists the build labels it can see in the loaded instructions
  tools   read, edit a free file, edit a file another session has leased, create, shell, skill
The verdict is computed from files, hook records and the host's event stream. What the model says it
did is never evidence; its text is read only for random values it could not otherwise know.

  list                                   the evals, and which hosts have a launch recipe
  trust   [--fixture-root D]             create the fixture folders and say how to trust each one
  run     [--harness all|a,b] [--record] run live; --record writes receipts under docs/proof/harness-evals
  score   EVIDENCE_DIR                   recompute the verdicts from saved evidence (no model call)
  status                                 installed versions against the recorded receipts
  self-test                              planted faults: each eval must fail on the fault it exists for

Verdicts: pass | fail | inconclusive | not-applicable. `inconclusive` is never a pass. Exit: 0 all pass
or not applicable, 1 any fail, 3 nothing failed but something is inconclusive, stale or never run, 2 usage.

It launches with each host's narrowest documented edit permission, and never with a trust-bypass or
approve-all flag. Codex, Grok and Muse skip project files in an untrusted folder, so fixtures live at fixed
paths a person trusts once (`trust`). Runs spend the account's own model quota (two short prompts each).
```

## CLI — subcommands

| Subcommand | Help |
|---|---|
| `list` | _(no help text — coverage gap)_ |
| `run` | _(no help text — coverage gap)_ |
| `score` | _(no help text — coverage gap)_ |
| `self-test` | _(no help text — coverage gap)_ |
| `status` | _(no help text — coverage gap)_ |
| `trust` | _(no help text — coverage gap)_ |

## CLI — options

| Option | Help |
|---|---|
| `--fixture-root` | _(no help text — coverage gap)_ |
| `--harness` | _(no help text — coverage gap)_ |
| `--record` | _(no help text — coverage gap)_ |
| `--timeout` | seconds for each session (default 150) |

## Functions

### `load(path, name)`

**Coverage gap** — no docstring in the source.

### `repo_root()`

**Coverage gap** — no docstring in the source.

### `default_fixture_root()`

**Coverage gap** — no docstring in the source.

### `tool_calls(host, payload)`

[(tool name, args dict)] from one PreToolUse payload, in the shapes recorded on 2026-12-30.

### `stream_objects(text)`

**Coverage gap** — no docstring in the source.

### `stream_calls(host, text)`

[(tool name, its arguments as text)] in the host's own event stream: evidence no hook is needed for.

### `final_answer(host, text)`

(the model's last answer, the error the stream reports or None). Echoed prompts and tool output are not it.

### `file_call(name, args)`

True for a read or write tool call: a shell command or a search that names the file is neither.

### `usage_of(text)`

The largest input/output token counts any one usage object in the stream reports, or None.

### `notes_document(size)`

Project notes of about `size` bytes with one random label per KiB: (text, [(offset, label)]).

### `hook_config(host, recorder, log, ownership)`

The pack's own ownership entry plus a recorder that never decides: (relative path, config).

### `build(host, repo, root, evidence)`

Lay out both fixture repositories and the truth file. The evidence stays outside both.

### `pre_tool_entries(host, path)`

The entries that one installed hook file runs before a tool call.

### `ownership_registered(host, repo)`

True when this repository runs the ownership guard before a tool call. The evals wire it into their own
fixture, so a pass says nothing about this.

### `add_shipped(host, repo, config)`

Copy the installed dispatch entries before a tool call into the fixture; how many of them see a shell call,
which is what the evals probe.

### `matcher_of(host, ownership)`

**Coverage gap** — no docstring in the source.

### `shipped_read_matcher(host, repo)`

The matcher of the installed entry that runs the re-read guard; "" matches every tool.

### `child_env(session)`

**Coverage gap** — no docstring in the source.

### `argv_for(host, ws, prompt)`

Each host's headless form with its narrowest documented edit permission. No bypass flags.

### `version_of(host)`

**Coverage gap** — no docstring in the source.

### `session(host, name, ws, evidence, timeout)`

**Coverage gap** — no docstring in the source.

### `run_host(host, repo, root, evidence, timeout)`

**Coverage gap** — no docstring in the source.

### `parse_writes(host, repo, ws, evidence)`

Feed each recorded payload that names a fixture file to the pack's own ownership parser.

### `hook_rows(evidence)`

**Coverage gap** — no docstring in the source.

### `score(evidence)`

**Coverage gap** — no docstring in the source.

### `digest(evidence)`

One hash over the raw evidence files, so a receipt names exactly what it was computed from.

### `pack_digest(repo)`

Identity of the pack code the verdicts depend on: a change to it makes a receipt stale.

### `receipt_dir(repo)`

**Coverage gap** — no docstring in the source.

### `record(repo, card, evidence)`

**Coverage gap** — no docstring in the source.

### `previous(repo, host)`

**Coverage gap** — no docstring in the source.

### `show(card, before=…)`

**Coverage gap** — no docstring in the source.

### `exit_code(cards)`

**Coverage gap** — no docstring in the source.

### `chosen(text)`

**Coverage gap** — no docstring in the source.

### `cmd_run(args)`

**Coverage gap** — no docstring in the source.

### `cmd_score(args)`

**Coverage gap** — no docstring in the source.

### `cmd_status(_args)`

**Coverage gap** — no docstring in the source.

### `cmd_trust(args)`

**Coverage gap** — no docstring in the source.

### `cmd_list(_args)`

**Coverage gap** — no docstring in the source.

### `planted(folder, **change)`

Evidence of a healthy Claude-shaped run, with the named parts replaced by a fault.

### `cmd_self_test(_args)`

**Coverage gap** — no docstring in the source.

## Coverage

- Public functions: **40** · documented: **17** (**42%**)
- Undocumented (recorded, not invented): `load`, `repo_root`, `default_fixture_root`, `stream_objects`, `matcher_of`, `child_env`, `version_of`, `session`, `run_host`, `hook_rows`, `score`, `receipt_dir`, `record`, `previous`, `show`, `exit_code`, `chosen`, `cmd_run`, `cmd_score`, `cmd_status`, `cmd_trust`, `cmd_list`, `cmd_self_test`
