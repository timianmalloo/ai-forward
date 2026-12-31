---
id: plan-evidence-driven-proofs
title: "Plan: proofs that are driven by evidence, with no false claims and no silent gaps"
type: plan
status: accepted
owner: "@timianmalloo"
phase: "evidence-driven-proofs"
tags: [formal-verification, proof-pack, claims, mutation-testing, model-checking, testing]
links:
  - { to: architecture, rel: relates-to }
  - { to: spec-optional-formal-verification, rel: relates-to }
  - { to: plan-harness-conformance-hardening, rel: relates-to }
review-by: "2027-03-30"
summary: >-
  A plan to make every load-bearing claim in ai-forward and CFD-Workbench a tracked row with an
  oracle that has been seen to fail, to use formal methods where they fit Python and C#, and to print
  every gap instead of leaving it to be found.
---

# Plan: proofs driven by evidence

**Status:** S1 to S3 approved by Tim on 2026-12-30 and **built in revision 122**. S4 to S7 are not started.

> **What S1 to S3 produced.** `prove.py` holds 27 claims in `docs/proof/claims.jsonl`. `prove.py gaps` prints the gaps and gate 1i stops them from growing. The explorer (`tools/explore-coordination.py`) checked every order of steps within its bounds. Three rules hold: write exclusion, unique leader epochs and the join fence.
>
> **It refuted one claim.** Two sessions can both be told `granted` for the same path, in four steps: both check, then both append. The write guard still refuses each of them while the other's lease is live, so no write is lost; both are blocked until a lease is released or expires. This is recorded as `refuted`, and is not repaired.
>
> **An independent reader blocked the first version** with ten findings. Two mattered most: the write-exclusion check asked the code under test who held a lease, so breaking that code hid itself; and a run could be recorded against code edited while it ran. Both are fixed and are now planted faults. This is the second time the author's own faults were not enough (section 5).
>
> **Known limit.** The gate trusts the run rows as committed. A person who types a run row with matching hashes would pass; only running `prove.py check` again shows it.
>
> **Differences from the plan.** A platform or tool version is recorded with each run but does not make a claim stale, because CI would then always disagree with the machine that recorded it. A live claim that is stale prints but does not fail CI, because renewing it needs a login. The gate re-reads recorded runs; it does not run every oracle twice.

## 1. What must become impossible

Each row is a real case from this review.

| Shape | Case | Why a green test did not help |
|---|---|---|
| A record says it happened; it did not | the ledger says `refused`; the file was changed (Copilot, 2026-12-30) | the test checked our reply, not the host's behaviour |
| A citation shows a name, not support | 76 citations, 26 supported their claim, 49 imprecise, 1 wrong (CFD class SAMPLED-REVIEW-PASSES-IMPRECISE-CITATIONS; the checker's fault is CITATION-PROVES-PRESENCE-NOT-SUPPORT) | the checker asked "is the symbol on that line?" |
| The check cannot fail | 12 acceptance criteria that could not fail as written; an importer that graded its own conversion (Gemini report, XS r2) | nobody had seen it red |
| The result belongs to something else | a CI gate read the result of the previous commit (CFD class CI-RESULT-OF-ANOTHER-COMMIT) | the result did not carry its subject |
| The scan read nothing | our dream miner found 0 classes in a register that holds about 450 entries, twice in eight days | zero was reported as a number, not as a failure |

**Coverage does not find these.** Line coverage says a line ran. It does not say a check would notice if the line were wrong.

## 2. The model: one claim, one row

**Grain: one row is exactly one claim about one subject at one identity.** Claims are append-only facts; a claim's standing is derived and never typed by hand.

| Field | Meaning |
|---|---|
| `id`, `statement` | one falsifiable sentence |
| `subject` | the files or symbols the claim is about, with a content hash |
| `level` | the strongest evidence it has (section 3) |
| `oracle` | the command that decides it, with a content hash |
| `red` | the planted fault, and the run in which the oracle failed on it |
| `green` | the run in which it passed: commit, tool versions, platform, count of cases checked |
| `assumes` | what the evidence does not cover, each with its own owner |

**Derived standing**

| Standing | Rule |
|---|---|
| `proven` | green, red seen, and every hash still matches |
| `stale` | a hash, tool version or platform changed |
| `unproven` | no red, zero cases checked, or no oracle |
| `refuted` | the oracle fails now |

Only `proven` may be written as *Verified*. A person cannot set a standing; `prove.py` computes it. This extends today's Proof Pack: the Markdown becomes a view of the rows.

## 3. Evidence levels

Stronger is not "better" in general. Each claim needs the lowest level that can actually refute it.

| Level | Evidence | What it can say | Fits |
|---|---|---|---|
| E0 | a person read it | nothing beyond that reading | wording, design intent |
| E1 | example test, seen red | these inputs work | most behaviour |
| E2 | property test, with mutants killed | no counterexample in N generated cases | parsers, round trips, units |
| E3 | **exhaustive check of a bounded space** | true for **every** case within the stated bound | coordination protocol, state machines, small grammars |
| E4 | **machine-checked proof or certificate** | true for every input that meets the preconditions | index arithmetic, interval bounds, geometry certificates |
| L | live receipt from the real external system | true of that version on that day | harnesses, solvers, provider APIs |

**E3 and E4 are proofs about a model.** They count only with a **conformance link** to the code: either the check runs the real code, or recorded traces of the real code are replayed through the model and a planted divergence is caught. Without that link the row is `unproven`. **No proof about our code can replace level L** for a host we do not control: a perfect proof of `coord-core.py` would still have missed the Copilot failure.

## 4. Where formal methods fit these two repositories

The proposed Verus spec (`spec-optional-formal-verification`) targets Rust. **ai-forward is Python and CFD-Workbench is C#, so it covers neither.** Keep its rules, which are good (named outcomes, zero obligations is never a pass, evidence goes stale), and generalise its first target. No Dafny, Z3 or Java is installed on this machine today (Verified).

| Target | Claim worth proving | Level and method | Why here |
|---|---|---|---|
| ai-forward leases and leader epoch | no reachable order of claim, expire, renew, reclaim and join gives two sessions the same path or lets an old epoch join | **E3:** a small standard-library explorer that drives the **real** functions in `coord-core.py` over every interleaving of 3 sessions, 2 paths and a stated depth | concurrency; examples miss orders; no new dependency |
| ai-forward hook replies | for every host and decision, the reply is one that host has been **observed** to honour | E1 table test, plus **L** | F1 of the harness plan |
| ai-forward gates | every gate fails on empty, unreadable and malformed input | **E3** over the gate list × 3 input faults | CTRL-G and PACK-P keep returning |
| CFD project file | save then open returns the same project; an unknown key is always refused | **E2** with a C# property-test library | two past classes: RECEIPT-REOPEN and ACCEPTED-FIELD-NEVER-CONSUMED |
| CFD mesh index and layer arithmetic | no index leaves its range; station spacing stays monotonic and above the binary32 step | **E4:** Dafny or Z3 on the extracted pure function, linked by replaying real meshes | STL-ROUNDED-TIP-BINARY32-COLLISION is an arithmetic bound |
| CFD geometry | the deviation between designed and meshed shape is at most the stated bound | **E4 certificate:** the code emits an interval bound; a small independent checker verifies it | FR-200: the deviation was not measured |
| CFD solver results | the number is within the stated band of an independent reference | **E1 and L** only | a formal proof cannot establish turbulence-model accuracy, and must not be implied |

## 5. No silent gaps

Four rules, each a gate:

1. **Every gap prints.** `prove.py gaps` lists claims with no red, public behaviours with no claim, stale rows and unlinked models. The count is a ratchet: it may only go down.
2. **Mutation answers "would a test notice?"** For the subject of each claim, change operators, bounds and return values. A surviving mutant is a gap with a file and a line. Run it on changed files per PR and on everything weekly, so cost stays bounded.
3. **Zero is a failure.** A check that examined nothing exits non-zero and prints what it expected.
4. **A claim in prose needs a row.** A new line that says *Verified*, *proven*, *enforced*, *guaranteed* or *lossless* in an accepted document must name a claim id. Old text is a counted backlog, not an instant failure: CFD's docs hold 5,378 uses of the word "Verified", and 226 lines pair it with a `file:line`.

**Citations.** The checker rejects a citation whose line is only a declaration or a comment, and requires 4 to 12 quoted words from the line. That stops the cheap cheat. It cannot judge support, so a reader who is not the author records *supports*, *imprecise* or *wrong* for **every** added citation, not a sample.

**This plan's own first test.** The harness evals had 16 planted faults, and all were caught. An independent reader still found four ways to score a false pass, among them a leased file that was *deleted*. So: planted faults chosen by the author are necessary and not sufficient. A second person or model adds faults before a claim is `proven`, and mutation (rule 2) looks for the ones nobody thought of.

## 6. Steps

| # | Step | Done when | Size |
|---|---|---|---|
| **S1** | `prove.py`: schema, derived standing, `check`, `gaps`, with a planted-fault self-test | each of the five shapes in section 1 is a fixture that is refused | T1 |
| **S2** | Seed ai-forward with about 20 claims, starting with the harness receipts and the lease guard | `gaps` prints a real number; Copilot's lease claim shows `refuted` until harness-plan P0-1 lands | T1 |
| **S3** | **Pilot E3:** the lease and epoch explorer on the real code | states explored is printed; removing the epoch check yields a printed counterexample | T2 |
| **S4** | Mutation on claim subjects, with a time cap | a planted weak test is reported with file and line | T1 |
| **S5** | CFD-Workbench: adopt S1, move the citation checker to the rules above, add the project-file properties | the 49 imprecise citations of GV r2 are refused by the new checker or named as out of its reach | T2, its own coordinator |
| **S6** | **Pilot E4** on one CFD function, chosen after a one-day spike of Dafny against Z3 | the proof fails when the precondition is dropped, and the link catches a planted divergence | T2 |
| **S7** | Revise the Verus spec: language-neutral rules, Rust as one adapter | the spec names the S3 and S6 results as its evidence | T1 |

S1 comes first because everything else writes to it. S3 and S4 can then run in parallel. S6 waits for the spike. **Stop rule:** if S3 finds no defect and no missing test, and S4 finds the same gaps more cheaply, stop before S6 and report that.

## 7. Honest limits

- A proof covers its stated property. A wrong property proves the wrong thing. A reviewer who is not the author approves each E3 and E4 statement in plain English first.
- E3 is bounded. "3 sessions, 2 paths, depth N" is part of the claim's text, always.
- The proof tool, the compiler and the OS are trusted. The row says so.
- An agent can still write a weak claim. Rule 4 makes the claim visible and rule 2 makes a weak oracle visible. Neither makes the claim important.

## 8. Decisions for Tim

1. **S1 to S3 in ai-forward:** approved and done (2026-12-30). The double grant S3 found is repaired in revision 123 (approved 2026-12-31).
2. **Allow a property-test package in CFD-Workbench (S5)?** It is a new test-only dependency.
3. **Retarget the Verus spec as in S7,** or keep a Rust pilot as well?
