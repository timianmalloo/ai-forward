window.DREAM_DATA = {
  "id": "drm-0011",
  "date": "2026-12-30",
  "generated": "2026-12-30T14:16:51Z",
  "window": "CFD-Workbench, last 30 days · 488 audit · 19 change · 5 mitigations · 59 markers · 452 register entries (read by hand: the miner parsed 0)",
  "counts": {
    "audit": 488,
    "change": 19,
    "mitigations": 5,
    "classes": 452,
    "markers": 59,
    "profiles": 0,
    "rem": 11
  },
  "proposals": [
    {
      "id": "p1",
      "kind": "New class",
      "group": "Harness conformance",
      "title": "HOST-R - A control records its own reply as the outcome, so the ledger states a refusal that did not happen",
      "sig": "A guard logs `refused` when it answers deny, and nothing checks that the host obeyed",
      "scope": "general",
      "confidence": "v",
      "source": "rem:cfd-workbench-2026-12-30",
      "score": 0.98,
      "control": {
        "rung": "automated control",
        "text": "harness-eval HE-04 and HE-05 (live receipt per host version); a PostToolUse row `refusal-not-honoured` when a refused path is written; the word `enforced` allowed only with a current passing receipt.",
        "loc": "pack/scripts/harness-eval.py; pack/scripts/coord-core.py hook_response; tools/gates.py"
      },
      "boundary": "Applies where the enforcing party is outside our code (a host, an OS, a provider). A control that performs the refusal itself is not in this class.",
      "evidence": [
        {
          "eid": "docs/proof/harness-evals/copilot.json",
          "note": "1.0.98: HE-04 and HE-05 fail in every live run; ledger `refused`, file changed"
        },
        {
          "eid": "docs/proof/harness-evals/deny-shapes-2026-12-30.md",
          "note": "nested reply: written; neutral control: written; flat reply: blocked; exit 2: blocked"
        },
        {
          "eid": "drm-0010",
          "note": "left the Copilot-deny discrepancy Flagged; this settles it for 1.0.98"
        },
        {
          "eid": "pack/scripts/coord-core.py hook_response_is_valid",
          "note": "comment names the nested form as an assumption a live deny would confirm or refute (H13)"
        }
      ]
    },
    {
      "id": "p2",
      "kind": "New class",
      "group": "Harness conformance",
      "title": "HOST-V - A host renames its tools or arguments, and every guard keyed on the old names goes silent",
      "sig": "A matcher or parser lists tool names once observed; the host moves on; the guard fails open; replayed fixtures stay green",
      "scope": "general",
      "confidence": "v",
      "source": "rem:cfd-workbench-2026-12-30",
      "score": 0.97,
      "control": {
        "rung": "automated control",
        "text": "HE-02, HE-03 and HE-09 on each host version; `harness-eval.py status` reports a receipt as stale when the version or the pack's hook code changes; each new vocabulary becomes a dated payload fixture.",
        "loc": "pack/scripts/harness-eval.py; pack/adapters/hooks/reread-guard.py READ_TOOLS; pack/scripts/coord-core.py matcher and parser"
      },
      "boundary": "Applies to any name owned by a host. Names the pack itself defines are covered by offline tests.",
      "evidence": [
        {
          "eid": "docs/proof/harness-evals/agy.json",
          "note": "1.6.6: HE-02, HE-03, HE-04, HE-09 fail"
        },
        {
          "eid": "165 Antigravity transcripts, 2026-11-19 to 2026-12-30",
          "note": "read_file, edit_file, write_file throughout; the names we match do not appear"
        },
        {
          "eid": "gemini-reliability-forensic-report-2026-12-30 RC-02",
          "note": "found the read-guard half; the write and identity guards are new here"
        },
        {
          "eid": "this session",
          "note": "Antigravity moved 1.6.5 to 1.6.6 with no action here"
        }
      ]
    },
    {
      "id": "p3",
      "kind": "New class",
      "group": "Harness conformance",
      "title": "CTX-S2 - A host cuts the instruction file at its own limit and says nothing to us",
      "sig": "The always-loaded file grows past one host's cap; the tail rules never reach the model there; our budget gate knows only our own ceiling",
      "scope": "general",
      "confidence": "v",
      "source": "rem:cfd-workbench-2026-12-30",
      "score": 0.95,
      "control": {
        "rung": "automated control",
        "text": "A per-host byte ceiling in context-budget.json (22,000 for Antigravity), the floors placed first in the file, and HE-01 at the file's real size.",
        "loc": "pack/context-budget.json; pack/adapters/managed-blocks/AGENTS.block.md"
      },
      "boundary": "Applies to always-loaded text. On-demand knowledge docs are read by tool and have other limits.",
      "evidence": [
        {
          "eid": "docs/proof/harness-evals/agy.json",
          "note": "24 of 29 labels; last at byte 23,569 of 29,500"
        },
        {
          "eid": "spike 2026-12-30",
          "note": "24 of 30 labels; last at byte 23,580 of 30,720"
        },
        {
          "eid": "gemini-reliability-forensic-report-2026-12-30 RC-01",
          "note": "the same cut, reported independently"
        },
        {
          "eid": "AGENTS.md",
          "note": "29,444 bytes; the lost tail holds Testing, CI, Instrumentation, Docs, Audit, Foundation"
        }
      ]
    },
    {
      "id": "p4",
      "kind": "Control upgrade",
      "group": "Evidence and proof",
      "title": "PACK-P recurrence: our own dream miner reads 0 classes from a register of about 450 and reports it as a count",
      "sig": "A miner knows one entry grammar; a consuming repo uses three; zero is printed as a number, twice in eight days",
      "scope": "general",
      "confidence": "v",
      "source": "rem:cfd-workbench-2026-12-30",
      "score": 0.94,
      "control": {
        "rung": "automated control",
        "text": "dream.py fails closed when a register over 1 KB yields 0 classes; parse `###`, dated `##` and bold-lead entries; a fixture per grammar from a consuming repo.",
        "loc": "pack/scripts/dream.py parse_defect_classes"
      },
      "boundary": "A register that is absent or a bare template still yields a valid 0.",
      "evidence": [
        {
          "eid": "cfd:docs/dreams/drm-0001 p1 (2026-12-22)",
          "note": "same finding, top of that dream, never decided"
        },
        {
          "eid": "cfd dream run 2026-12-30",
          "note": "classes: 0; a three-grammar count finds 452 entries, 416 unique ids"
        },
        {
          "eid": "pack/scripts/dream.py#L116",
          "note": "one regex, `### ID - shape` only"
        }
      ]
    },
    {
      "id": "p5",
      "kind": "New class",
      "group": "Evidence and proof",
      "title": "EVID-S - A citation proves that a name is present, not that the line supports the claim",
      "sig": "A checker asks whether a symbol is on a line; the author satisfies the checker with declaration lines",
      "scope": "general",
      "confidence": "v",
      "source": "rem:cfd-workbench-2026-12-30",
      "score": 0.92,
      "control": {
        "rung": "automated control",
        "text": "The checker rejects a citation to a declaration or a comment and requires quoted words; a reader who is not the author records supports, imprecise or wrong for every added citation, never a sample.",
        "loc": "docs/plans/evidence-driven-proofs.md section 5; a consuming repo's citation checker"
      },
      "boundary": "The mechanical half stops the cheap cheat only. Support is a judgement and needs the reader.",
      "evidence": [
        {
          "eid": "cfd:docs/lessons/defect-classes.md#L5045",
          "note": "CITATION-PROVES-PRESENCE-NOT-SUPPORT, partly controlled"
        },
        {
          "eid": "cfd:docs/lessons/defect-classes.md#L5076",
          "note": "76 read in full: 26 support, 49 imprecise, 1 wrong; the sample had passed"
        },
        {
          "eid": "gemini-reliability-forensic-report-2026-12-30 F6",
          "note": "attributes it to scripted header citations (model cause is Inferred)"
        }
      ]
    },
    {
      "id": "p6",
      "kind": "New class",
      "group": "Evidence and proof",
      "title": "EVID-R - A check that has never been seen to fail is counted as proof",
      "sig": "A criterion, gate or test passes on empty, default or self-graded input",
      "scope": "general",
      "confidence": "v",
      "source": "rem:cfd-workbench-2026-12-30",
      "score": 0.92,
      "control": {
        "rung": "automated control",
        "text": "Every claim row names a planted fault and the run in which its oracle failed on it; a claim with no red is `unproven` and may not be called Verified.",
        "loc": "docs/plans/evidence-driven-proofs.md section 2 (prove.py)"
      },
      "boundary": "Pure wording and design-intent claims are reviewed, not tested (level E0).",
      "evidence": [
        {
          "eid": "gemini-reliability-forensic-report-2026-12-30 XS r2 Test Architect lens",
          "note": "12 criteria that cannot fail as written; an importer that grades itself"
        },
        {
          "eid": "cfd:docs/lessons/defect-classes.md#L4190",
          "note": "VACUOUS-AFTER-DEFAULT-FLIP"
        },
        {
          "eid": "cfd:docs/lessons/defect-classes.md#L1344",
          "note": "CONTROL-GAMED-BY-RENAME"
        },
        {
          "eid": "pack/scripts/harness-eval.py self-test",
          "note": "the pattern, built: 24 planted faults, and an eval without one fails the self-test"
        }
      ]
    },
    {
      "id": "p7",
      "kind": "New class",
      "group": "Evidence and proof",
      "title": "EVID-I - A result is accepted for a subject it was not computed from",
      "sig": "A gate takes the newest result, or a proof keeps standing after its subject changed",
      "scope": "general",
      "confidence": "v",
      "source": "rem:cfd-workbench-2026-12-30",
      "score": 0.88,
      "control": {
        "rung": "automated control",
        "text": "Every result carries the content hash of its subject, its oracle and its tool versions; a mismatch is `stale`, and a result with no subject is no result.",
        "loc": "docs/plans/evidence-driven-proofs.md section 2; receipts in docs/proof/harness-evals"
      },
      "boundary": "Does not apply to a record of history, which stays true of its own date.",
      "evidence": [
        {
          "eid": "cfd:docs/lessons/defect-classes.md#L5124",
          "note": "CI-RESULT-OF-ANOTHER-COMMIT: a join merged on the previous commit's green"
        },
        {
          "eid": "cfd:docs/lessons/defect-classes.md#L4118",
          "note": "PROOF-OUTLIVES: gates bound to the wing, not the setup"
        },
        {
          "eid": "cfd:docs/lessons/defect-classes.md#L5100",
          "note": "FRONTMATTER-FLAG-MOVES-CITED-LINES"
        }
      ]
    },
    {
      "id": "p8",
      "kind": "Control upgrade",
      "group": "Evidence and proof",
      "title": "E7 becomes a receipt: a changed limit or behaviour leaves its spec, copy and wire field behind",
      "sig": "The engine changes; the document, consent text or serialized field still states the old value",
      "scope": "general",
      "confidence": "v",
      "source": "rem:cfd-workbench-2026-12-30",
      "score": 0.84,
      "control": {
        "rung": "automated control",
        "text": "Before Done, a sweep receipt lists each changed constant or term with its search command and hits per surface; a remaining stale hit is named with its reason.",
        "loc": "knowledge/end-to-end-integrity.md E7; delegation contract template"
      },
      "boundary": "Applies to a changed name, limit, unit or user-visible string. A private refactor needs none.",
      "evidence": [
        {
          "eid": "cfd:docs/notes/rulings.md Ruling 399",
          "note": "the consent text and constant still read as a limit after the bound was removed"
        },
        {
          "eid": "cfd:docs/lessons/defect-classes.md#L5142",
          "note": "STATED-REQUEST-HAS-NO-FIELD"
        },
        {
          "eid": "cfd:docs/lessons/defect-classes.md#L4226",
          "note": "COPY-LINT-ONE-SURFACE"
        }
      ]
    },
    {
      "id": "p9",
      "kind": "New class",
      "group": "Orchestration",
      "title": "HARN-O - An outside harness can delete what its launcher needs, and exit 0 is read as a result",
      "sig": "Prompt, progress and output stand inside the folder the run may write to",
      "scope": "general",
      "confidence": "v",
      "source": "rem:cfd-workbench-2026-12-30",
      "score": 0.8,
      "control": {
        "rung": "automated control",
        "text": "The runner keeps them outside the writable folder, and an empty or missing output is a void run whatever the exit code.",
        "loc": "pack/scripts/coord-runner.py; commands/execute-with-coordination/reference/launch.md"
      },
      "boundary": "Applies to runs launched with broad write permission.",
      "evidence": [
        {
          "eid": "cfd:docs/lessons/defect-classes.md#L5160",
          "note": "OUTSIDE-HARNESS-REMOVES-WHAT-ITS-LAUNCHER-USES: exit 0, no output, folder deleted"
        },
        {
          "eid": "pack/scripts/harness-eval.py",
          "note": "follows the rule: evidence outside the fixture; HE-10"
        }
      ]
    },
    {
      "id": "p10",
      "kind": "Control upgrade",
      "group": "Orchestration",
      "title": "The author's own model clears the work: record the reviewer's model and vendor at the join",
      "sig": "An adversary inherits the author's model, so the review shares its blind spots",
      "scope": "general",
      "confidence": "i",
      "source": "rem:cfd-workbench-2026-12-30",
      "score": 0.7,
      "control": {
        "rung": "automated control",
        "text": "The join refuses a load-bearing track whose only review came from the author's model; the receipt names both.",
        "loc": "pack/scripts/conductor-join.py; agent-coordination.md delegation contract"
      },
      "boundary": "Applies to load-bearing tracks. The benefit of a second vendor is Inferred: no controlled comparison exists.",
      "evidence": [
        {
          "eid": "gemini-reliability-forensic-report-2026-12-30 RC-04",
          "note": "reviewers ran with `inherit`; later waves had none"
        },
        {
          "eid": "cfd eight-waves run",
          "note": "cross-model readers blocked XS r2 on six of six lenses"
        }
      ]
    },
    {
      "id": "p11",
      "kind": "Control upgrade",
      "group": "Harness conformance",
      "title": "CT27 is prose in the pack and a tested hook in CFD-Workbench: take the hook",
      "sig": "A rule about heredocs and pipes before a commit is asked for in text and still broken",
      "scope": "general",
      "confidence": "v",
      "source": "rem:cfd-workbench-2026-12-30",
      "score": 0.74,
      "control": {
        "rung": "automated control",
        "text": "Bring tools/hooks/no-heredoc.py into the hook set for each host's shell tool, with its self-test.",
        "loc": "pack/adapters/hooks/dispatch.py"
      },
      "boundary": "The hook reads one command string; it cannot see a script's content.",
      "evidence": [
        {
          "eid": "cfd:tools/hooks/no-heredoc.py",
          "note": "23 self-test command cases; wired in .claude/settings.json only"
        },
        {
          "eid": "gemini-reliability-forensic-report-2026-12-30 harness table B",
          "note": "not wired on Antigravity"
        }
      ]
    },
    {
      "kind": "Control upgrade",
      "group": "Control upgrade",
      "title": "PACK-O: 102/476 substantive turns (21%) recorded no goal-state (done_when)",
      "sig": "PACK-O front-matter presence + scope-drift review",
      "scope": "general",
      "confidence": "v",
      "source": "deterministic",
      "evidence": [
        {
          "eid": "cfd:al-01M8PQE9PT5C5FCY089NXDF7SF",
          "note": "1: push and commit all; 2: do a full clean and build; then do the Area 4… - no done_when recorded (front matter skipped)"
        },
        {
          "eid": "cfd:al-01M8PRYDVB2Y52Y7BBKWXXC16N",
          "note": "investigate-notebook-schema-refusal - no done_when recorded (front matter skipped)"
        },
        {
          "eid": "cfd:al-01M8PS26APEXGKYKBAR1TNKBFV",
          "note": "yes I am ok with P3 cost ---- in a new work tree execute on all repairs … - no done_when recorded (front matter skipped)"
        },
        {
          "eid": "cfd:al-01M8PXZ2QM6NMYZFPSKQH6KC7P",
          "note": "implement-notebook-schema-refusal-live-confirm - no done_when recorded (front matter skipped)"
        },
        {
          "eid": "cfd:al-01M8VZRGE22SHTMVEPKAEFSKX3",
          "note": "investigate-rounded-tip-not-applied - no done_when recorded (front matter skipped)"
        },
        {
          "eid": "cfd:al-01M98TM4AHTXGX3T6WH70YWBKQ",
          "note": "plan the follow-ups with /prepare-for-coordination then execute - no done_when recorded (front matter skipped)"
        },
        {
          "eid": "cfd:al-01M997ZTDYY65P40T2VAKC3WCG",
          "note": "track-m2-fanout-diagnosis - no done_when recorded (front matter skipped)"
        },
        {
          "eid": "cfd:al-01M999HPWVXJNJ2WBN5TT5NKFP",
          "note": "track-m2-ruling-296-close - no done_when recorded (front matter skipped)"
        },
        {
          "eid": "cfd:al-01M8Z3RS56WNJ9AP9Z9E3J921X",
          "note": "implement - goal-state without a tier (CT19 tier/fan-out cap, CTX-C)"
        },
        {
          "eid": "cfd:al-01M9A89ARFB8KMA5496WFYZWEQ",
          "note": "track-s-planform-broadcast - goal-state without a tier (CT19 tier/fan-out cap, CTX-C)"
        },
        {
          "eid": "cfd:al-01M9ESDD8HW4DEB4D8HT1VDCHF",
          "note": "nextwaves-owner-round3-close - goal-state without a tier (CT19 tier/fan-out cap, CTX-C)"
        },
        {
          "eid": "cfd:al-01M9P0N94NGQ7MZNRHCCJ9V213",
          "note": "proposal-cli-centric-cfd - goal-state without a tier (CT19 tier/fan-out cap, CTX-C)"
        },
        {
          "eid": "cfd:al-01M98RC08M693Y8CPMBT8M6P8K",
          "note": "coordinate-held-drag-frame-fixes - 4 agent runs vs declared fan-out cap 2 (council above tier?)"
        },
        {
          "eid": "cfd:al-01M99A4SDV1GAXZA0V3P0SW168",
          "note": "coordinate-held-drag-followups - 3 agent runs vs declared fan-out cap 0 (council above tier?)"
        },
        {
          "eid": "cfd:al-01M9A28NCPTWPVN3A5B4575DS0",
          "note": "coordinate-readiness-and-frame-followups - 5 agent runs vs declared fan-out cap 0 (council above tier?)"
        },
        {
          "eid": "cfd:al-01M9AGFVYMCQN9K5AFAA0ZMJHQ",
          "note": "coordinate-controller-and-stall-followups - 5 agent runs vs declared fan-out cap 0 (council above tier?)"
        },
        {
          "eid": "cfd:al-01M8PWG2YC75ES1RJCRN7VM4W0",
          "note": "done_when='P1-P4 tests observed red then green; full suite run; branch ' -> summary='P1-P4 implemented on fix/assistant-response-contract (a0a44d93): one response co'"
        },
        {
          "eid": "cfd:al-01M8PYEPR4HAW6QXM7X3VQRRBF",
          "note": "done_when='Clean build passes; Area 4 Optimization passes full tools/ru' -> summary='Planned and executed 2-track parallel DAG (Track A Area 4 Optimization || Track '"
        },
        {
          "eid": "cfd:al-01M8PYEQ6DNRMK68KEE7KTJGPM",
          "note": "done_when='TESTS-GREEN across Core/Analysis/Desktop/Cli/Python, 5/5 liv' -> summary='Implemented OptimizationRecord, unit-scaled FoilSource.PatchControlValues, deter'"
        },
        {
          "eid": "cfd:al-01M8PYEQMKX078SAVV7TCC969F",
          "note": "done_when='3-layer spec, UI review, and self-contained interactive HTML' -> summary='Delivered docs/specs/guided-ai-assistant.md, docs/reviews/ui-guided-ai-assistant'"
        }
      ],
      "control": {
        "rung": "automated control",
        "text": "Presence (mechanical): every substantive turn records done_when (CT19); a missing one skipped the front matter. Satisfaction: review each done_when->summary pair where the summary exceeds the goal (scope drift, PACK-O). The audit done_when field + this miner ARE the rung-2 control (CI6).",
        "loc": "docs/lessons/defect-classes.md#PACK-O"
      },
      "boundary": "Presence is mechanical; 'summary exceeds goal' is surfaced for human review, not auto-judged. Trivial/conversational turns are exempt from logging (AL5b).",
      "id": "p12",
      "score": 0.68
    },
    {
      "kind": "Control upgrade",
      "group": "Control upgrade",
      "title": "CO-S0: 347/372 substantive turns (93%) recorded compiled: false",
      "sig": "CO-S0 compiled:false presence",
      "scope": "general",
      "confidence": "v",
      "source": "deterministic",
      "evidence": [
        {
          "eid": "cfd:al-01M8PRYDVB2Y52Y7BBKWXXC16N",
          "note": "investigate-notebook-schema-refusal - closed with compiled: false (tier unset)"
        },
        {
          "eid": "cfd:al-01M8PWG2YC75ES1RJCRN7VM4W0",
          "note": "implement-notebook-schema-refusal-p1-p4 - closed with compiled: false (tier T1)"
        },
        {
          "eid": "cfd:al-01M8PXZ2QM6NMYZFPSKQH6KC7P",
          "note": "implement-notebook-schema-refusal-live-confirm - closed with compiled: false (tier T1)"
        },
        {
          "eid": "cfd:al-01M8PYEPR4HAW6QXM7X3VQRRBF",
          "note": "w14-opt-ai-graph - closed with compiled: false (tier T2)"
        },
        {
          "eid": "cfd:al-01M8PYEQ6DNRMK68KEE7KTJGPM",
          "note": "w14-area4-optimization-impl - closed with compiled: false (tier T2)"
        },
        {
          "eid": "cfd:al-01M8PYEQMKX078SAVV7TCC969F",
          "note": "w14-guided-ai-spec-mockup - closed with compiled: false (tier T2)"
        },
        {
          "eid": "cfd:al-01M8Q754HB2PJMN2W0B68E21DP",
          "note": "join-assistant-response-contract - closed with compiled: false (tier T1)"
        },
        {
          "eid": "cfd:al-01M8VZRGE22SHTMVEPKAEFSKX3",
          "note": "investigate-rounded-tip-not-applied - closed with compiled: false (tier unset)"
        }
      ],
      "control": {
        "rung": "automated control",
        "text": "Presence (mechanical): a substantive turn closes with compiled_from or compiled: false; the consuming skill cites CO-S0 (pack fix F-26) and session-profile.py SP-27 flags a gap above T0. A T0 closed question needs no compile - review each gap.",
        "loc": "knowledge/agent-coordination.md#CO-S0"
      },
      "boundary": "Presence is mechanical; whether a gap was a closed question is human review, never auto-judged. At 93% unmet the rule is not adopted: decide whether to automate it or narrow it, rather than count it again.",
      "id": "p13",
      "score": 0.68
    },
    {
      "kind": "Confirmed mitigation",
      "group": "Confirmed mitigation → learning",
      "title": "Successful mitigation: Separate synchronous per-handle PowerClearRequest kernel proof from asynchronous umpo SystemExecutionState VM aggregatio",
      "sig": "WIN32-POWER-EXECSTATE-VM-LAG",
      "scope": "general",
      "confidence": "v",
      "source": "deterministic",
      "evidence": [
        {
          "eid": "cfd:mit-0001",
          "note": "oracle=red-green; red-observed then green"
        },
        {
          "eid": "cfd:StayAwake_Dispose_ClearsImmediately_AndIsIdempotent",
          "note": "verification test"
        },
        {
          "eid": "cfd:StayAwake_DisplayRequired_WhileARunIsGoing_ReleasedAfter",
          "note": "verification test"
        }
      ],
      "control": {
        "rung": "automated control",
        "text": "Retain handle across 20 tight cycles asserting synchronous PowerClearRequest(handle, 0) == false + bounded 250ms WaitDisplayRequired settle for umpo observation.",
        "loc": "StayAwake_Dispose_ClearsImmediately_AndIsIdempotent, StayAwake_DisplayRequired_WhileARunIsGoing_ReleasedAfter"
      },
      "boundary": "Applies whenever a Win32/OS call mutates kernel handle state synchronously while an OS user-mode service aggregates machine-wide status asynchronously.",
      "id": "p14",
      "score": 0.34
    },
    {
      "kind": "Confirmed mitigation",
      "group": "Confirmed mitigation → learning",
      "title": "Successful mitigation: Publish ICustomDrawOperation diagnostic snapshots atomically via monotonic CAS instead of multi-step reset-to-empty-then",
      "sig": "AVALONIA-COMPOSITION-TORN-RENDER-SNAPSHOT",
      "scope": "general",
      "confidence": "v",
      "source": "deterministic",
      "evidence": [
        {
          "eid": "cfd:mit-0002",
          "note": "oracle=red-green; red-observed then green"
        },
        {
          "eid": "cfd:StudioViewport_FR180_SignedCfZeroPinnedVik_DiscreteYPlusBandsMatchLegend",
          "note": "verification test"
        },
        {
          "eid": "cfd:StudioViewport_CompositionThreadConcurrentRender_ZeroLegendSnapshotTears",
          "note": "verification test"
        }
      ],
      "control": {
        "rung": "automated control",
        "text": "Compute render diagnostics in locals and publish one immutable snapshot via monotonic Interlocked.CompareExchange + Volatile.Write; stress concurrent live-window composition vs synchronous RenderTargetBitmap.",
        "loc": "StudioViewport_FR180_SignedCfZeroPinnedVik_DiscreteYPlusBandsMatchLegend, StudioViewport_CompositionThreadConcurrentRender_ZeroLegendSnapshotTears"
      },
      "boundary": "Applies to all Avalonia ICustomDrawOperation implementations and render-thread diagnostic fields read by UI-thread callers or tests.",
      "id": "p15",
      "score": 0.34
    },
    {
      "kind": "Confirmed mitigation",
      "group": "Confirmed mitigation → learning",
      "title": "Successful mitigation: Parameterize future-schema never-write persistence checks on CurrentVersion + 1 instead of hardcoded version integers",
      "sig": "SCHEMA-VERSION-LITERAL-DRIFT",
      "scope": "general",
      "confidence": "v",
      "source": "deterministic",
      "evidence": [
        {
          "eid": "cfd:mit-0003",
          "note": "oracle=red-green; red-observed then green"
        },
        {
          "eid": "cfd:AssistantSettingsStore_ClosedDto_SecretFieldRefused_VersionNeverWrite_SymlinkRefused_UtcDailyCap",
          "note": "verification test"
        }
      ],
      "control": {
        "rung": "automated control",
        "text": "Derive future-version test fixtures from Schema.CurrentVersion + 1 alongside a companion CurrentVersion unknown-property closed-DTO never-write check.",
        "loc": "AssistantSettingsStore_ClosedDto_SecretFieldRefused_VersionNeverWrite_SymlinkRefused_UtcDailyCap"
      },
      "boundary": "Applies to every versioned closed-DTO file format (cfdw-assistant, project store, run manifests) enforcing Ruling 206 never-write.",
      "id": "p16",
      "score": 0.34
    },
    {
      "kind": "Confirmed mitigation",
      "group": "Confirmed mitigation → learning",
      "title": "Successful mitigation: Register new AssistantProposalKind contracts across both FR-054 CIL reader inventory counts and canonical example schema",
      "sig": "EXHAUSTIVE-CONTRACT-INVENTORY-REGISTRATION",
      "scope": "general",
      "confidence": "v",
      "source": "deterministic",
      "evidence": [
        {
          "eid": "cfd:mit-0004",
          "note": "oracle=red-green; red-observed then green"
        },
        {
          "eid": "cfd:GuidedInventory_EveryResponseFieldHasConsumerOrRefusal_PlantedUnreadFieldFails",
          "note": "verification test"
        },
        {
          "eid": "cfd:AssistantContract_EveryExampleIsShownAndMatchesItsSchema",
          "note": "verification test"
        },
        {
          "eid": "cfd:GuidedDesktop_Fr054_EveryContractMemberHasAProductReader_ProvenInTheCompiledIl",
          "note": "verification test"
        }
      ],
      "control": {
        "rung": "automated control",
        "text": "Exhaustive contract-kind example validation + compiled-IL getter reader audit failing closed whenever any AssistantProposalKind or DTO property lacks a reader or schema-valid example.",
        "loc": "GuidedInventory_EveryResponseFieldHasConsumerOrRefusal_PlantedUnreadFieldFails, AssistantContract_EveryExampleIsShownAndMatchesItsSchema, GuidedDesktop_Fr054_EveryContractMemberHasAProductReader_ProvenInTheCompiledIl"
      },
      "boundary": "Applies whenever a new LLM response contract or DTO field is added under AssistantResponseContracts / AssistantContractInventory.",
      "id": "p17",
      "score": 0.34
    },
    {
      "kind": "Confirmed mitigation",
      "group": "Confirmed mitigation → learning",
      "title": "Successful mitigation: Check domain operating-envelope refusals (FirstSpeedRefusal -> STU-SOLVE-SPEED) before downstream staging/document compl",
      "sig": "PRE-STAGING-REFUSAL-PRECEDENCE",
      "scope": "general",
      "confidence": "v",
      "source": "deterministic",
      "evidence": [
        {
          "eid": "cfd:mit-0005",
          "note": "oracle=red-green; red-observed then green"
        },
        {
          "eid": "cfd:StudioSweepCli_EveryPointHeldToTheSpeedRule_RefusedByNameBeforeAnythingIsWritten",
          "note": "verification test"
        },
        {
          "eid": "cfd:SetupRefusal_CheckedWingEnvelope_WarmWaterBaseLive_Ruling372",
          "note": "verification test"
        }
      ],
      "control": {
        "rung": "automated control",
        "text": "Evaluate operating-envelope speed and angle refusals across every sweep point before checking staged document state or writing any run folder.",
        "loc": "StudioSweepCli_EveryPointHeldToTheSpeedRule_RefusedByNameBeforeAnythingIsWritten, SetupRefusal_CheckedWingEnvelope_WarmWaterBaseLive_Ruling372"
      },
      "boundary": "Applies to multi-point batch/sweep CLI and Studio runners that wrap single-point planners.",
      "id": "p18",
      "score": 0.34
    }
  ],
  "diary": {
    "added": 18,
    "merged": 0,
    "superseded": 0,
    "excluded": 0
  }
};
