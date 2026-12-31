---
id: api-prove
title: "API — prove.py"
type: api
status: accepted
owner: "@timianmalloo"
tags: [api, scripts, generated]
links:
  - { to: api-index, rel: refines }
review-by: "2027-03-03"
summary: >-
  prove.py - one claim, one row; its standing is computed, never typed (stdlib only).
---

# `prove.py`

*Generated from `pack/scripts/prove.py` by `tools/build-api-docs.py`. Do not edit by hand — edit the source docstrings and regenerate.*

## Summary

```text
prove.py - one claim, one row; its standing is computed, never typed (stdlib only).

A claim is worth its oracle, and an oracle nobody has seen fail proves nothing. So `check` runs each
claim's oracle twice in a scratch copy of the repository: once as it is (green), once with the claim's
planted fault in the code (it must fail). Both runs are appended to the register with the hashes of the
subject and the oracle, and a later change to either makes the claim `stale`.

  check  [--claim ID ...] [--record] [--jobs N]   run oracles; --record appends the runs
  gaps                                            every claim that is not proven, and what has no claim
  gate                                            exit 1 when the gaps are worse than the recorded limits
  receipt --host H --eval HE-nn                   oracle for a live claim: reads a harness-eval receipt
  self-test                                       the five ways a false claim used to pass; each is refused

Register: docs/proof/claims.jsonl, append-only. `{"kind": "claim"}` rows define (the last row for an id
wins); `{"kind": "run"}` rows are facts written by `check`; the last `{"kind": "limits"}` row is the ratchet.

Standing: `proven` = the oracle passed, checked at least one case, failed on the planted fault, and no hash
has changed since. `stale` = a hash changed. `refuted` = the oracle fails now. `unproven` = anything else.
Levels: E1 example, E2 property, E3 every case in a stated bound, E4 machine-checked, L live receipt. E3 and
E4 also need `link`, the oracle's own evidence that its model is the code.

An oracle prints `cases: N` or unittest's `Ran N tests`; exit 0 holds, 3 no evidence. Any other exit must
name what failed (`FAIL:`, `COUNTEREXAMPLE`, `NOT LINKED`): without that it is a crash, which refutes a green
run and never counts as noticing the planted fault.
```

## CLI — subcommands

| Subcommand | Help |
|---|---|
| `check` | _(no help text — coverage gap)_ |
| `gaps` | _(no help text — coverage gap)_ |
| `gate` | _(no help text — coverage gap)_ |
| `receipt` | _(no help text — coverage gap)_ |
| `self-test` | _(no help text — coverage gap)_ |

## CLI — options

| Option | Help |
|---|---|
| `--claim` | only this claim (repeatable) |
| `--eval` | _(no help text — coverage gap)_ |
| `--host` | _(no help text — coverage gap)_ |
| `--jobs` | scratch copies used at once (default 4) |
| `--record` | append the runs to the register |

## Types

### `Bad`

The register cannot be trusted as it stands; nothing is computed from it.

## Functions

### `problems_of(claim)`

**Coverage gap** — no docstring in the source.

### `read_register(repo)`

({id: claim}, {id: last run}, limits). A row that does not parse stops everything.

### `digest(repo, names)`

One hash over the files' content (line endings normalised). A missing file is part of the identity.

### `identity(repo, claim)`

**Coverage gap** — no docstring in the source.

### `standing(repo, claim, run)`

(standing, why). The only place a standing is decided.

### `copy_tree(repo, target)`

The tracked and new files as they are now. The planted fault never touches the working tree.

### `cases_in(text)`

**Coverage gap** — no docstring in the source.

### `ask(tree, claim)`

**Coverage gap** — no docstring in the source.

### `plant(tree, fault)`

Apply the fault; returns the original bytes. The text must occur exactly once and still compile.

### `check_one(tree, claim)`

**Coverage gap** — no docstring in the source.

### `check(repo, claims, jobs)`

{id: run row}. Each worker owns one scratch copy, so a planted fault meets only its own oracle.

### `survey(repo, claims, runs)`

**Coverage gap** — no docstring in the source.

### `unclaimed(repo, claims)`

Pack scripts and hooks no claim names: behaviour people rely on, with nothing recorded about it.

### `over_limit(claims, table, bare, limits)`

What is worse than the recorded limits. A live claim cannot be renewed in CI, so its staleness only prints.

### `show(claims, table)`

**Coverage gap** — no docstring in the source.

### `repo_root()`

**Coverage gap** — no docstring in the source.

### `cmd_check(args)`

**Coverage gap** — no docstring in the source.

### `cmd_gaps(_args)`

**Coverage gap** — no docstring in the source.

### `cmd_gate(_args)`

**Coverage gap** — no docstring in the source.

### `cmd_receipt(args)`

Exit 0 only for a passing verdict that was computed with the pack code that is here now.

### `cmd_self_test(_args)`

**Coverage gap** — no docstring in the source.

## Coverage

- Public functions: **21** · documented: **9** (**43%**)
- Undocumented (recorded, not invented): `problems_of`, `identity`, `cases_in`, `ask`, `check_one`, `survey`, `show`, `repo_root`, `cmd_check`, `cmd_gaps`, `cmd_gate`, `cmd_self_test`
