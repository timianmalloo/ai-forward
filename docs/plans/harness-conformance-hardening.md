---
id: plan-harness-conformance-hardening
title: "Plan: harden pack conformance across harnesses"
type: plan
status: accepted
owner: "@timianmalloo"
phase: "harness-conformance"
tags: [harness, conformance, hooks, evals, antigravity, copilot, codex, grok]
links:
  - { to: architecture, rel: relates-to }
  - { to: note-20260919-cross-harness-smoke-test-readiness, rel: relates-to }
  - { to: note-20260920-agy-hooks-loaded-but-not-enabled, rel: relates-to }
review-by: "2027-03-30"
summary: >-
  Live evals on 2026-12-30 found that the pack's lease guard stops nothing on Copilot CLI 1.0.98 or
  Antigravity 1.6.6, and that Antigravity drops the last fifth of AGENTS.md. This plan repairs those
  gaps, makes a live receipt the only source of the word "enforced", and catches the next host change.
---

# Plan: harden pack conformance across harnesses

**Status:** approved by Tim on 2026-12-30. **P0-1 to P0-4 and P1-1 are done in revision 122.** P1-4 and P1-5 are done in revision 124 (2026-12-31). The other rows are not started.

> **After revision 122** (live, 2026-12-30): Claude Code, Copilot CLI and Antigravity each pass all ten evals. The table in section 1 is the state *before* the repair. Current state: `harness-eval.py status`.
>
> **Found while repairing:** the re-read guard answered `allow` to every Antigravity call it saw. Matching the shell tool without changing that would have approved shell commands for the user, so it now prints nothing unless it warns. The lease hook had the same fault on Claude-format hosts through the emitted plugin (matcher `.*`): it answered `allow` to any shell command. It now gives no opinion on a call that writes nothing. `AGENTS.md` went from 29,460 to 19,209 bytes; the budget gate checks one limit (22,000), not one per host, because one file serves every host. The Copilot reply keeps the nested form next to the flat one, for the plugin's Claude-format events, whose reply shape is not measured.
**Confidence labels:** Verified = observed on this machine on 2026-12-30. Inferred and Flagged are marked.

## 1. Result first

| Harness | Pass | Fail | Inconclusive | What it means |
|---|---|---|---|---|
| Claude Code 2.1.358 | 10 | 0 | 0 | the working control |
| Copilot CLI 1.0.98 | 8 | **2** | 0 | a refused write happens anyway, and our ledger says it was refused |
| Antigravity 1.6.6 | 4 | **5** | 1 | read guard, lease guard and identity guard never act; AGENTS.md is cut |
| Codex 0.180.0 | 4 | 0 | 5 | (1 not applicable) **2026-12-31, folder trusted: 8 pass, 1 inconclusive.** The lease guard holds. The git-identity guard is wired since revision 125 and waits for the owner's approval in `/hooks`; until then Codex skips it (HE-09) |
| Grok Build 1.0.122 | 2 | 0 | 8 | **2026-12-31, folder trusted: HE-03 failed (its `write` tool was not matched); 10 pass after the fix in revision 124** |
| Muse 1.5.5 | 2 | 0 | 2 | (6 not applicable: no hook surface) untrusted, it skips `AGENTS.md` and project skills, and says so. **2026-12-31, trusted: 4 pass, 6 not applicable** |

Receipts: `docs/proof/harness-evals/`. The Copilot HE-04 and HE-05 failures, and Antigravity's five, were the same in every live run (five or more). An independent Test Architect read blocked the first version of the evals; its ten findings are fixed, and each scoring hole it found is now a planted fault.

## 2. Findings

**F1 — Copilot ignores our deny (Verified).** `coord-core.py` `hook_response` answers Copilot with the nested `hookSpecificOutput` form. With one variable changed at a time, the nested form let the write through, exactly as the neutral control did; the flat `{"permissionDecision": "deny"}` form and exit code 2 both blocked it (`docs/proof/harness-evals/deny-shapes-2026-12-30.md`). The git-identity guard uses exit code 2, and HE-09 passes on Copilot for that reason. The code comment already called the nested form "a deliberate, recorded assumption" that a live deny would "confirm or refute". It is refuted. The readiness note records Copilot as *enforcing* on 1.0.80; whether 1.0.80 honoured the nested form or that test used another path is Flagged.

**F2 — the ledger records refusals that did not happen (Verified).** In F1 the decision ledger holds `COORD-REFUSED` for a file that was then changed. Anyone auditing the ledger reads a false statement.

**F3 — every Antigravity file guard is dead (Verified).** The host now calls `read_file`, `edit_file` and `write_file` with `Path`. The pack matches `view_file`, `write_to_file`, `replace_file_content` with `AbsolutePath` or `TargetFile`. In the 165 Antigravity transcripts on this machine (2026-11-19 to 2026-12-30) the old names do not appear. Changing the matcher alone is **not** enough: the ownership parser also rejects the new payload.

**F4 — Antigravity cuts AGENTS.md (Verified).** The last visible label was at byte 23,569 of 29,500, and at 23,580 of a 30,720-byte file, so the limit is about 23.6 to 24.6 KB. This repository's file is 29,460 bytes (29,444 when measured); CFD-Workbench's is 30,685. The lost part holds Testing, CI, Instrumentation, Docs Explorer, Audit and Foundation.

**F5 — Antigravity does honour a deny (Verified).** A `{"decision": "deny"}` reply stopped the call on 1.6.5. `git-identity-guard.py` leaves Antigravity unwired because "this pack has never observed agy's PreToolUse DENY contract". That reason is gone.

**F6 — offline tests cannot see any of this (Verified).** They replay payloads recorded once. All of them stayed green.

**F7 — hosts change without us (Verified).** Antigravity moved from 1.6.5 to 1.6.6 during this session, with no action by anyone here.

### The Gemini reliability report, checked

| Report claim | Check | Result |
|---|---|---|
| Token totals of four sessions | recounted from raw transcripts | **Confirmed**, all four exact |
| AGENTS.md cut near 23.9 KB | canary eval | **Confirmed** |
| Re-read guard matches the wrong tool | live payload | **Confirmed**, and wider than reported: the write and identity guards too (F3) |
| `agy -p` prints no usage | run with `--output-format stream-json` | **Only true of the default text output.** The JSON stream carries usage, so a launcher flag replaces the report's transcript harvester |
| 34 % vs 90 % citation support; root causes in model behaviour | CFD register and rulings hold the 26/49/1 count | Count confirmed in the register; the causes stay **Inferred** (one task per model, different tasks) |

## 3. The rule this plan installs

> **A harness channel is `enforced` only while a current receipt says so.** Current means: this host version, this platform, this pack hook code and `AGENTS.md` size. Otherwise it is `observed-only`, and the coordinator plans as if the guard were absent.

This keeps ADR-0014: every harness stays a first-class target. A failed eval is a bug to fix in our adapter, never a reason to drop a host.

## 4. Work

Each step is red first: the named eval fails today and must pass after.

| # | Step | Surfaces it must reach | Proof |
|---|---|---|---|
| **P0-1** | Copilot deny: emit the flat form; keep the neutral `{}` | `coord-core.py` `hook_response`, `hook_response_is_valid`, their tests, hook README | HE-04 and HE-05 pass on Copilot; the nested form fails a unit test |
| **P0-2** | Antigravity vocabulary: accept `read_file`, `edit_file`, `write_file` and `Path`; keep the old names | `reread-guard.py`, `coord-core.py` (matcher **and** parser), `agy.ai-forward-hooks.json`, `agy-surface.md`, `INSTALL.md`, pack-apply migration | HE-02, HE-03, HE-04 pass on Antigravity |
| **P0-3** | Wire `git-identity-guard.py` on Antigravity (`run_command`, `CommandLine`) | `dispatch.py` plan, guard, hook JSON, surface doc | HE-09 passes: it runs a real identity command through the **shipped** wiring, so a parser-only fix still fails |
| **P0-4** | Correct the record now: the readiness note calls Copilot's edit boundary *enforcing*. Add a dated correction there and in the hook README, and state Antigravity's as not working until P0-2 | readiness note (line 53), hook README, `agy-surface.md` | the P1-2 gate fails on the note as it stands today |
| **P1-1** | Fit AGENTS.md under the smallest measured limit: **22,000 bytes**, as a ratchet per host in `context-budget.json`. Move the optional blocks (UI craft, visual assets, Obsidian, Graphify) to pointers; put Testing, Audit and Foundation **first** | managed block, `context-budget.json`, budget gate, Muse pin | HE-01 passes on Antigravity; the gate fails on a planted 22,001-byte file |
| **P1-2** | Gate: a table that maps each hook channel to its eval id. A doc may say *enforced* or *enforcing* for that channel only while the receipt passes; a channel with no eval (Muse, session tables) is listed as exempt with a reason | new check in `tools/gates.py`, surface docs, notes | red on the readiness note before P0-4; red on a planted doc that claims Copilot's edit boundary is enforced; green on an exempt row |
| **P1-3** | `pack-doctor` prints `harness-eval.py status`; `/execute-with-coordination` refuses to rely on a lease for a harness whose HE-04 is not a current pass | `pack-doctor.py`, `coord-runner.py` preflight, skill text | planted stale receipt → preflight refuses |
| **P1-4** | The ledger records what happened, not what was asked: on `PostToolUse`, a write to a refused path appends `refusal-not-honoured` | `coord-core.py`, heartbeat hook, board | HE-05 on a planted disobedient host shows the correction row |
| **P1-5** | Trust the Codex, Grok and Muse fixture folders (Tim, once), then run them | none | no `inconclusive` left for want of trust |
| **P2-1** | Bring CFD's `no-heredoc.py` into the pack: CT27 is prose here and a tested hook there | hooks, `dispatch.py`, each host's shell tool name | its self-test, plus a new HE-11 |
| **P2-2** | Outside-harness launches: prompt, progress and output stand outside the folder the run may write to; empty output with exit 0 is a void run | `coord-runner.py`, `launch.md` | planted run that deletes its folder still leaves a verdict |
| **P2-3** | Record the reviewer's model and vendor at a join, and refuse a load-bearing join reviewed only by the author's own model | `conductor-join.py`, delegation contract | planted same-model receipt → refused |
| **P2-4** | Muse moved from 1.4.10 to 1.5.5 since the pack measured it: re-measure its prefix and skills | `muse-surface.md`, `context-budget.json` | the pinned numbers name 1.5.5 |

**Order.** P0-1, P0-2 and P0-3 all touch `coord-core.py` or the hook set, so they are one track, not three. P0-4 lands with them. P1-1 is independent and can run beside it. P1-2 needs P0-4.

**Release.** One pack revision for P0, then `/updatepack` in CFD-Workbench, whose lease guard has the same two holes today.

## 5. When the evals run

- **On a host change:** `status` costs nothing. P1-3 calls it from `pack-doctor`, so drift is seen at grounding.
- **Before** a multi-harness run and before a pack release: `run --record`.
- **Not in CI:** the runs need personal logins and quota. CI runs `self-test` and the P1-2 gate over the committed receipts.

## 6. Risks and limits

- HE-01 and HE-06 depend on a model's answer. Repeat once before calling a regression. Two early false alarms came from the eval's own prompt and were fixed.
- An eval shows behaviour in a small fixture, not under load or in long sessions. Compaction loss is not covered.
- Until P0 ships, treat leases as advisory on Copilot and Antigravity: give those workers their own worktree.
- Headless Claude did not load `CLAUDE.md` from a folder under the system temp directory, but did in a cache folder, in this repository and in a linked worktree. The cause is unknown (Flagged). Do not dispatch Claude into the temp directory.

## 7. Decisions (Tim, 2026-12-30)

1. **P0:** approved; done in revision 122.
2. **22,000 bytes for AGENTS.md:** approved; done in revision 122.
3. **Trusting the fixture folders on Codex, Grok and Muse:** agreed. The trust step itself is Tim's to run; `harness-eval.py trust` prints it. Until then their hook evals stay inconclusive.
