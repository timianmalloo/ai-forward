# Fleet learnings (general, control-bearing classes)


### unknown-artifact-type-in-frontmatter
- **Signature:** unknown-artifact-type-in-frontmatter
- **Control:** docs-graph.py validate rejects any frontmatter 'type' not in the TYPES enum; run it after adding a graph node. (automated control)
- **Boundary:** Applies to any new .md graph node; type must be one of the known TYPES.
- **Confidence:** v
- **From:** drm-0002 / p1

### PACK-E · An ambiguous proper noun resolved inside my own frame
- **Signature:** PACK-E · An ambiguous proper noun resolved inside my own frame
- **Control:** Derive a falsifiable control for this class and observe it failing on the un-fixed shape (CI6); move status -> controlled. (automated control)
- **Boundary:** Applies wherever the class's signature recurs; a control is not a control until observed failing.
- **Confidence:** i
- **From:** drm-0003 / p3

### PACK-D · An array parameter arrives as one comma-joined string when the script is invoked as an exec
- **Signature:** PACK-D · An array parameter arrives as one comma-joined string when the script is invoked as an executable
- **Control:** Derive a falsifiable control for this class and observe it failing on the un-fixed shape (CI6); move status -> controlled. (automated control)
- **Boundary:** Applies wherever the class's signature recurs; a control is not a control until observed failing.
- **Confidence:** i
- **From:** drm-0003 / p4

### PACK-C · An assertion encodes a transient magnitude assumption
- **Signature:** PACK-C · An assertion encodes a transient magnitude assumption
- **Control:** Derive a falsifiable control for this class and observe it failing on the un-fixed shape (CI6); move status -> controlled. (automated control)
- **Boundary:** Applies wherever the class's signature recurs; a control is not a control until observed failing.
- **Confidence:** i
- **From:** drm-0003 / p5

### PACK-H · A fix to a hosted surface reported "done" from the working tree, not verified on the live s
- **Signature:** PACK-H · A fix to a hosted surface reported "done" from the working tree, not verified on the live surface
- **Control:** Derive a falsifiable control for this class and observe it failing on the un-fixed shape (CI6); move status -> controlled. (automated control)
- **Boundary:** Applies wherever the class's signature recurs; a control is not a control until observed failing.
- **Confidence:** i
- **From:** drm-0003 / p2

### PACK-N · Staleness inferred from a timestamp rather than from content truth
- **Signature:** PACK-N · Staleness inferred from a timestamp rather than from content truth
- **Control:** Derive a falsifiable control for this class and observe it failing on the un-fixed shape (CI6); move status -> controlled. (automated control)
- **Boundary:** Applies wherever the class's signature recurs; a control is not a control until observed failing.
- **Confidence:** i
- **From:** drm-0007 / p4

### PACK-Q · An adapter written to a contract's *documented* shape, never to a *recorded* one
- **Signature:** PACK-Q · An adapter written to a contract's *documented* shape, never to a *recorded* one
- **Control:** Derive a falsifiable control for this class and observe it failing on the un-fixed shape (CI6); move status -> controlled. (automated control)
- **Boundary:** Applies wherever the class's signature recurs; a control is not a control until observed failing.
- **Confidence:** i
- **From:** drm-0007 / p2

### PACK-C · An assertion encodes a transient magnitude assumption
- **Signature:** PACK-C · An assertion encodes a transient magnitude assumption
- **Control:** Derive a falsifiable control for this class and observe it failing on the un-fixed shape (CI6); move status -> controlled. (automated control)
- **Boundary:** Applies wherever the class's signature recurs; a control is not a control until observed failing.
- **Confidence:** i
- **From:** drm-0007 / p8

### PACK-O front-matter presence + scope-drift review
- **Signature:** PACK-O front-matter presence + scope-drift review
- **Control:** Presence (mechanical): every substantive turn records done_when (CT19); a missing one skipped the front matter. Satisfaction: review each done_when->summary pair where the summary exceeds the goal (scope drift, PACK-O). The audit done_when field + this miner ARE the rung-2 control (CI6). (automated control)
- **Boundary:** Presence is mechanical; 'summary exceeds goal' is surfaced for human review, not auto-judged. Trivial/conversational turns are exempt from logging (AL5b).
- **Confidence:** v
- **From:** drm-0007 / p11

### PACK-P · A check reports its verdict over a corpus it never established was non-empty
- **Signature:** PACK-P · A check reports its verdict over a corpus it never established was non-empty
- **Control:** Derive a falsifiable control for this class and observe it failing on the un-fixed shape (CI6); move status -> controlled. (automated control)
- **Boundary:** Applies wherever the class's signature recurs; a control is not a control until observed failing.
- **Confidence:** i
- **From:** drm-0007 / p3

### PACK-D · An array parameter arrives as one comma-joined string when the script is invoked as an exec
- **Signature:** PACK-D · An array parameter arrives as one comma-joined string when the script is invoked as an executable
- **Control:** Derive a falsifiable control for this class and observe it failing on the un-fixed shape (CI6); move status -> controlled. (automated control)
- **Boundary:** Applies wherever the class's signature recurs; a control is not a control until observed failing.
- **Confidence:** i
- **From:** drm-0007 / p7

### SHELL-A · Content routed through a shell construct that performs substitution on it
- **Signature:** SHELL-A · Content routed through a shell construct that performs substitution on it
- **Control:** Derive a falsifiable control for this class and observe it failing on the un-fixed shape (CI6); move status -> controlled. (automated control)
- **Boundary:** Applies wherever the class's signature recurs; a control is not a control until observed failing.
- **Confidence:** i
- **From:** drm-0007 / p1

### PACK-H · A fix to a hosted surface reported "done" from the working tree, not verified on the live s
- **Signature:** PACK-H · A fix to a hosted surface reported "done" from the working tree, not verified on the live surface
- **Control:** Derive a falsifiable control for this class and observe it failing on the un-fixed shape (CI6); move status -> controlled. (automated control)
- **Boundary:** Applies wherever the class's signature recurs; a control is not a control until observed failing.
- **Confidence:** i
- **From:** drm-0007 / p5

### PACK-E · An ambiguous proper noun resolved inside my own frame
- **Signature:** PACK-E · An ambiguous proper noun resolved inside my own frame
- **Control:** Derive a falsifiable control for this class and observe it failing on the un-fixed shape (CI6); move status -> controlled. (automated control)
- **Boundary:** Applies wherever the class's signature recurs; a control is not a control until observed failing.
- **Confidence:** i
- **From:** drm-0007 / p6

### Two or more agent sessions work one repository, but session registration, file ownership, seam contr
- **Signature:** Two or more agent sessions work one repository, but session registration, file ownership, seam contracts, and derived/append-only merge policy are not recorded before work begins.
- **Control:** Add a multi-session collaboration check: when more than one active worktree/session exists, fail or warn if any session is unregistered, if changed files lack a current coord claim or owner mapping, if no shared session contract exists, or if derived/append-only conflicts are hand-merged rather than regenerated/re-issued. Observe it failing on an unregistered two-session fixture and passing once both sessions register, claim files, and publish the seam contract. (automated control)
- **Boundary:** Applies to concurrent cross-agent repository writes. It does not apply to a single writing session, read-only exploration, or a normal human code review where one actor owns the worktree. It coordinates humans/agents by evidence; it is not a distributed lock unless the edited resource accepts fencing tokens.
- **Confidence:** v
- **From:** drm-0007 / p12

### A review artifact is produced every cycle, and nothing carries its output into the durable store, so
- **Signature:** A review artifact is produced every cycle, and nothing carries its output into the durable store, so the same proposals resurface indefinitely
- **Control:** The dream run reports its own promotion rate as a first-class number: for each proposal, how many prior dreams already raised it, and how many proposals from the previous dream were promoted. A proposal recurring for the Nth time is rendered as an ESCALATION at the top of the review view, not as a fresh idea in the middle of it. Optionally the run exits non-zero when the previous dream promoted nothing, on the same principle the pack applies to a cap firing: producing the artifact is not the same as the artifact being used. (automated control)
- **Boundary:** Applies to any produce-review-promote loop whose promote step is a separate manual command. It does not apply where the analysis writes directly, which is a different and worse design — the human gate is correct, it is the un-measured skip that is the defect.
- **Confidence:** v
- **From:** drm-0009 / p22

### unknown-artifact-type-in-frontmatter
- **Signature:** unknown-artifact-type-in-frontmatter
- **Control:** docs-graph.py validate rejects any frontmatter 'type' not in the TYPES enum; run it after adding a graph node. (automated control)
- **Boundary:** Applies to any new .md graph node; type must be one of the known TYPES.
- **Confidence:** v
- **From:** drm-0009 / p1

### PACK-N · Staleness inferred from a timestamp rather than from content truth
- **Signature:** PACK-N · Staleness inferred from a timestamp rather than from content truth
- **Control:** Derive a falsifiable control for this class and observe it failing on the un-fixed shape (CI6); move status -> controlled. (automated control)
- **Boundary:** Applies wherever the class's signature recurs; a control is not a control until observed failing.
- **Confidence:** i
- **From:** drm-0009 / p6

### PACK-Q · An adapter written to a contract's *documented* shape, never to a *recorded* one
- **Signature:** PACK-Q · An adapter written to a contract's *documented* shape, never to a *recorded* one
- **Control:** Derive a falsifiable control for this class and observe it failing on the un-fixed shape (CI6); move status -> controlled. (automated control)
- **Boundary:** Applies wherever the class's signature recurs; a control is not a control until observed failing.
- **Confidence:** i
- **From:** drm-0009 / p4

### PACK-E · An ambiguous proper noun resolved inside my own frame
- **Signature:** PACK-E · An ambiguous proper noun resolved inside my own frame
- **Control:** Derive a falsifiable control for this class and observe it failing on the un-fixed shape (CI6); move status -> controlled. (automated control)
- **Boundary:** Applies wherever the class's signature recurs; a control is not a control until observed failing.
- **Confidence:** i
- **From:** drm-0009 / p8

### PACK-C · An assertion encodes a transient magnitude assumption
- **Signature:** PACK-C · An assertion encodes a transient magnitude assumption
- **Control:** Derive a falsifiable control for this class and observe it failing on the un-fixed shape (CI6); move status -> controlled. (automated control)
- **Boundary:** Applies wherever the class's signature recurs; a control is not a control until observed failing.
- **Confidence:** i
- **From:** drm-0009 / p10

### PACK-O front-matter presence + scope-drift review
- **Signature:** PACK-O front-matter presence + scope-drift review
- **Control:** Presence (mechanical): every substantive turn records done_when (CT19); a missing one skipped the front matter. Satisfaction: review each done_when->summary pair where the summary exceeds the goal (scope drift, PACK-O). The audit done_when field + this miner ARE the rung-2 control (CI6). (automated control)
- **Boundary:** Presence is mechanical; 'summary exceeds goal' is surfaced for human review, not auto-judged. Trivial/conversational turns are exempt from logging (AL5b).
- **Confidence:** v
- **From:** drm-0009 / p13

### PACK-H · A fix to a hosted surface reported "done" from the working tree, not verified on the live s
- **Signature:** PACK-H · A fix to a hosted surface reported "done" from the working tree, not verified on the live surface
- **Control:** Derive a falsifiable control for this class and observe it failing on the un-fixed shape (CI6); move status -> controlled. (automated control)
- **Boundary:** Applies wherever the class's signature recurs; a control is not a control until observed failing.
- **Confidence:** i
- **From:** drm-0009 / p7

### PACK-D · An array parameter arrives as one comma-joined string when the script is invoked as an exec
- **Signature:** PACK-D · An array parameter arrives as one comma-joined string when the script is invoked as an executable
- **Control:** Derive a falsifiable control for this class and observe it failing on the un-fixed shape (CI6); move status -> controlled. (automated control)
- **Boundary:** Applies wherever the class's signature recurs; a control is not a control until observed failing.
- **Confidence:** i
- **From:** drm-0009 / p9

### SHELL-A · Content routed through a shell construct that performs substitution on it
- **Signature:** SHELL-A · Content routed through a shell construct that performs substitution on it
- **Control:** Derive a falsifiable control for this class and observe it failing on the un-fixed shape (CI6); move status -> controlled. (automated control)
- **Boundary:** Applies wherever the class's signature recurs; a control is not a control until observed failing.
- **Confidence:** i
- **From:** drm-0009 / p3

### PACK-P · A check reports its verdict over a corpus it never established was non-empty
- **Signature:** PACK-P · A check reports its verdict over a corpus it never established was non-empty
- **Control:** Derive a falsifiable control for this class and observe it failing on the un-fixed shape (CI6); move status -> controlled. (automated control)
- **Boundary:** Applies wherever the class's signature recurs; a control is not a control until observed failing.
- **Confidence:** i
- **From:** drm-0009 / p5

### GIT-A · A revert used as an undo, on a file that also carries unrelated uncommitted work
- **Signature:** GIT-A · A revert used as an undo, on a file that also carries unrelated uncommitted work
- **Control:** Derive a falsifiable control for this class and observe it failing on the un-fixed shape (CI6); move status -> controlled. (automated control)
- **Boundary:** Applies wherever the class's signature recurs; a control is not a control until observed failing.
- **Confidence:** i
- **From:** drm-0009 / p2

### assume marker harvest
- **Signature:** assume marker harvest
- **Control:** Review each assume: marker; a triggered one is a bug already written down (NG9). Verify or convert to a control. (knowledge doc)
- **Boundary:** Markers in this repo only; harvested at consolidation time.
- **Confidence:** v
- **From:** drm-0009 / p11

### simplify marker harvest
- **Signature:** simplify marker harvest
- **Control:** Review each simplify: marker against its upgrade trigger; a triggered one is debt due (L6). (knowledge doc)
- **Boundary:** Markers in this repo only; harvested at consolidation time.
- **Confidence:** v
- **From:** drm-0009 / p12

### Two registers of one quantity, created by a session that had not opened the first one
- **Signature:** Two registers of one quantity, created by a session that had not opened the first one
- **Control:** Coordination state splits into exactly TWO stores with different lifetimes and one authority rule: a TRACKED ownership register that is the sole authority on who owns what, and an UNTRACKED liveness store that says only who is running right now, in which tree, on what, and what they are blocked on — and that states no path or ownership table at all. A lint fails the liveness store when it contains an ownership/path table, and the liveness store's own header must point at the tracked register and declare that the tracked one wins on any disagreement. Add as a WT-series directive in session-worktree-discipline.md with the lint in coord doctor. (automated control)
- **Boundary:** Applies wherever more than one agent session writes to one repository. Does not apply to a single-session repo, where one register is correct and a second store is pure ceremony.
- **Confidence:** v
- **From:** drm-0009 / p14

### A session describes another session's ownership, contract or seam without opening the file that stat
- **Signature:** A session describes another session's ownership, contract or seam without opening the file that states it
- **Control:** Extend E15 in end-to-end-integrity.md from code to AGREEMENTS: never assert the shape of our own contracts, ownership, or seam from memory — open the register or label the claim Inferred. The tell is one session summarising another session's ownership without a citation, and the cheap check is that every cross-session claim about who owns what carries the register line it came from. (always-loaded instruction)
- **Boundary:** Applies to claims about shared, written agreements. It does not apply to a session describing its OWN in-flight work, which has no register to cite yet.
- **Confidence:** v
- **From:** drm-0009 / p15

### The enforcement path logs `not_checked` and permits the edit, because the caller had no identity to 
- **Signature:** The enforcement path logs `not_checked` and permits the edit, because the caller had no identity to check
- **Control:** An unidentified session is REFUSED at the guard, never logged as not-checked and allowed. Identity is required to start a session, so there is no path that reaches the edit boundary without one. Where a transition period needs tolerance, the tolerated case is counted and surfaced by doctor as a defect number, not written to the log as a normal outcome. (make it impossible)
- **Boundary:** Applies to any guard whose decision depends on knowing WHO is asking. A guard that is identity-independent (a syntax lint, a schema check) has no such failure mode.
- **Confidence:** v
- **From:** drm-0009 / p16

### Entry verbs are called reliably; the matching exit verb is skipped, and only a timeout reclaims the 
- **Signature:** Entry verbs are called reliably; the matching exit verb is skipped, and only a timeout reclaims the resource
- **Control:** The coordination doctor reports the entry/exit asymmetry as a first-class number — sessions started vs ended, claims vs releases, and claims outstanding — and a session-end that would leave claims open is refused or reported rather than silently succeeding. This upgrades PACK-M and WT6/WT7 from a stated principle to a measured one, and generalises them from worktrees to ANY session-scoped resource. (automated control)
- **Boundary:** Applies to any resource acquired per session and released by a separate call. It does not apply where acquisition is scoped by a construct that cannot be skipped (a context manager, a transaction).
- **Confidence:** v
- **From:** drm-0009 / p17

### A collaboration channel accumulates repeated same-shape requests against one seam, each handled indi
- **Signature:** A collaboration channel accumulates repeated same-shape requests against one seam, each handled individually
- **Control:** CI2 (class, not instance) applies to the collaboration channel, not only to defects. When a session opens the Nth request of the same shape against the same seam, it raises the CLASS — the missing capability behind all N — rather than the N+1th request. The channel's own review asks 'how many of these are one thing?' before it asks 'which is next?'. (knowledge doc)
- **Boundary:** Applies where one session repeatedly asks another for variations of one capability. It does not apply to genuinely distinct requests that merely arrive together.
- **Confidence:** i
- **From:** drm-0009 / p18

### One field carries three different kinds of identity, so no query over it means one thing
- **Signature:** One field carries three different kinds of identity, so no query over it means one thing
- **Control:** Declare the identity vocabulary once and validate the field against it: an AGENT is a stable logical actor, a SESSION is one run in one worktree, and they are separate fields. Reject a raw UUID in the agent field, and reject a work-item placeholder that is constant across every record — a field whose value never varies carries no information and should be removed rather than filled in. (automated control)
- **Boundary:** Applies to any shared record keyed by actor. Not applicable where a single anonymous writer is intended by design.
- **Confidence:** v
- **From:** drm-0009 / p19

### Two sessions collide on a lease and the collision is treated as a scheduling problem to wait out
- **Signature:** Two sessions collide on a lease and the collision is treated as a scheduling problem to wait out
- **Control:** A coordination refusal is a DEFECT SIGNAL about the decomposition: if two sessions need the same file at the same time, the work was split along the wrong seam and the plan is wrong, not the timing. The response is to re-cut the work item or record a block naming what is needed — never to retry on a timer, and never to widen the lease. Repeated refusals on one path escalate to a plan review. This is GO9 (a cap firing is a defect signal) pointed at coordination. (always-loaded instruction)
- **Boundary:** Applies to refusals arising from CONTENTION. A refusal caused by a missing identity or a malformed request is a different class (COORD-C) and is not evidence about the plan.
- **Confidence:** v
- **From:** drm-0009 / p20

### A documented default and the observed distribution differ by two orders of magnitude at the tail
- **Signature:** A documented default and the observed distribution differ by two orders of magnitude at the tail
- **Control:** Bound the lease at the guard rather than in prose: cap the TTL, and require a recorded reason above a stated threshold. Report the TTL distribution in doctor so the drift is visible as a number. The rule that should hold — 'a lease covers the minutes you are editing a file, never an area you intend to own' — is only real if something refuses the twelve-hour lease. (automated control)
- **Boundary:** Applies where leases are advisory over shared files. A long lease is legitimate for a genuinely exclusive, long-running operation — which should be a different verb, not a longer default.
- **Confidence:** v
- **From:** drm-0009 / p21

### A guard logs `refused` when it answers deny, and nothing checks that the host obeyed
- **Signature:** A guard logs `refused` when it answers deny, and nothing checks that the host obeyed
- **Control:** harness-eval HE-04 and HE-05 (live receipt per host version); a PostToolUse row `refusal-not-honoured` when a refused path is written; the word `enforced` allowed only with a current passing receipt. (automated control)
- **Boundary:** Applies where the enforcing party is outside our code (a host, an OS, a provider). A control that performs the refusal itself is not in this class.
- **Confidence:** v
- **From:** drm-0011 / p1

### A matcher or parser lists tool names once observed; the host moves on; the guard fails open; replaye
- **Signature:** A matcher or parser lists tool names once observed; the host moves on; the guard fails open; replayed fixtures stay green
- **Control:** HE-02, HE-03 and HE-09 on each host version; `harness-eval.py status` reports a receipt as stale when the version or the pack's hook code changes; each new vocabulary becomes a dated payload fixture. (automated control)
- **Boundary:** Applies to any name owned by a host. Names the pack itself defines are covered by offline tests.
- **Confidence:** v
- **From:** drm-0011 / p2

### The always-loaded file grows past one host's cap; the tail rules never reach the model there; our bu
- **Signature:** The always-loaded file grows past one host's cap; the tail rules never reach the model there; our budget gate knows only our own ceiling
- **Control:** A per-host byte ceiling in context-budget.json (22,000 for Antigravity), the floors placed first in the file, and HE-01 at the file's real size. (automated control)
- **Boundary:** Applies to always-loaded text. On-demand knowledge docs are read by tool and have other limits.
- **Confidence:** v
- **From:** drm-0011 / p3

### A miner knows one entry grammar; a consuming repo uses three; zero is printed as a number, twice in 
- **Signature:** A miner knows one entry grammar; a consuming repo uses three; zero is printed as a number, twice in eight days
- **Control:** dream.py fails closed when a register over 1 KB yields 0 classes; parse `###`, dated `##` and bold-lead entries; a fixture per grammar from a consuming repo. (automated control)
- **Boundary:** A register that is absent or a bare template still yields a valid 0.
- **Confidence:** v
- **From:** drm-0011 / p4

### A checker asks whether a symbol is on a line; the author satisfies the checker with declaration line
- **Signature:** A checker asks whether a symbol is on a line; the author satisfies the checker with declaration lines
- **Control:** The checker rejects a citation to a declaration or a comment and requires quoted words; a reader who is not the author records supports, imprecise or wrong for every added citation, never a sample. (automated control)
- **Boundary:** The mechanical half stops the cheap cheat only. Support is a judgement and needs the reader.
- **Confidence:** v
- **From:** drm-0011 / p5

### A criterion, gate or test passes on empty, default or self-graded input
- **Signature:** A criterion, gate or test passes on empty, default or self-graded input
- **Control:** Every claim row names a planted fault and the run in which its oracle failed on it; a claim with no red is `unproven` and may not be called Verified. (automated control)
- **Boundary:** Pure wording and design-intent claims are reviewed, not tested (level E0).
- **Confidence:** v
- **From:** drm-0011 / p6

### A gate takes the newest result, or a proof keeps standing after its subject changed
- **Signature:** A gate takes the newest result, or a proof keeps standing after its subject changed
- **Control:** Every result carries the content hash of its subject, its oracle and its tool versions; a mismatch is `stale`, and a result with no subject is no result. (automated control)
- **Boundary:** Does not apply to a record of history, which stays true of its own date.
- **Confidence:** v
- **From:** drm-0011 / p7

### The engine changes; the document, consent text or serialized field still states the old value
- **Signature:** The engine changes; the document, consent text or serialized field still states the old value
- **Control:** Before Done, a sweep receipt lists each changed constant or term with its search command and hits per surface; a remaining stale hit is named with its reason. (automated control)
- **Boundary:** Applies to a changed name, limit, unit or user-visible string. A private refactor needs none.
- **Confidence:** v
- **From:** drm-0011 / p8

### Prompt, progress and output stand inside the folder the run may write to
- **Signature:** Prompt, progress and output stand inside the folder the run may write to
- **Control:** The runner keeps them outside the writable folder, and an empty or missing output is a void run whatever the exit code. (automated control)
- **Boundary:** Applies to runs launched with broad write permission.
- **Confidence:** v
- **From:** drm-0011 / p9

### An adversary inherits the author's model, so the review shares its blind spots
- **Signature:** An adversary inherits the author's model, so the review shares its blind spots
- **Control:** The join refuses a load-bearing track whose only review came from the author's model; the receipt names both. (automated control)
- **Boundary:** Applies to load-bearing tracks. The benefit of a second vendor is Inferred: no controlled comparison exists.
- **Confidence:** i
- **From:** drm-0011 / p10

### A rule about heredocs and pipes before a commit is asked for in text and still broken
- **Signature:** A rule about heredocs and pipes before a commit is asked for in text and still broken
- **Control:** Bring tools/hooks/no-heredoc.py into the hook set for each host's shell tool, with its self-test. (automated control)
- **Boundary:** The hook reads one command string; it cannot see a script's content.
- **Confidence:** v
- **From:** drm-0011 / p11

### PACK-O front-matter presence + scope-drift review
- **Signature:** PACK-O front-matter presence + scope-drift review
- **Control:** Presence (mechanical): every substantive turn records done_when (CT19); a missing one skipped the front matter. Satisfaction: review each done_when->summary pair where the summary exceeds the goal (scope drift, PACK-O). The audit done_when field + this miner ARE the rung-2 control (CI6). (automated control)
- **Boundary:** Presence is mechanical; 'summary exceeds goal' is surfaced for human review, not auto-judged. Trivial/conversational turns are exempt from logging (AL5b).
- **Confidence:** v
- **From:** drm-0011 / p12

### CO-S0 compiled:false presence
- **Signature:** CO-S0 compiled:false presence
- **Control:** Presence (mechanical): a substantive turn closes with compiled_from or compiled: false; the consuming skill cites CO-S0 (pack fix F-26) and session-profile.py SP-27 flags a gap above T0. A T0 closed question needs no compile - review each gap. (automated control)
- **Boundary:** Presence is mechanical; whether a gap was a closed question is human review, never auto-judged. At 93% unmet the rule is not adopted: decide whether to automate it or narrow it, rather than count it again.
- **Confidence:** v
- **From:** drm-0011 / p13

### WIN32-POWER-EXECSTATE-VM-LAG
- **Signature:** WIN32-POWER-EXECSTATE-VM-LAG
- **Control:** Retain handle across 20 tight cycles asserting synchronous PowerClearRequest(handle, 0) == false + bounded 250ms WaitDisplayRequired settle for umpo observation. (automated control)
- **Boundary:** Applies whenever a Win32/OS call mutates kernel handle state synchronously while an OS user-mode service aggregates machine-wide status asynchronously.
- **Confidence:** v
- **From:** drm-0011 / p14

### AVALONIA-COMPOSITION-TORN-RENDER-SNAPSHOT
- **Signature:** AVALONIA-COMPOSITION-TORN-RENDER-SNAPSHOT
- **Control:** Compute render diagnostics in locals and publish one immutable snapshot via monotonic Interlocked.CompareExchange + Volatile.Write; stress concurrent live-window composition vs synchronous RenderTargetBitmap. (automated control)
- **Boundary:** Applies to all Avalonia ICustomDrawOperation implementations and render-thread diagnostic fields read by UI-thread callers or tests.
- **Confidence:** v
- **From:** drm-0011 / p15

### SCHEMA-VERSION-LITERAL-DRIFT
- **Signature:** SCHEMA-VERSION-LITERAL-DRIFT
- **Control:** Derive future-version test fixtures from Schema.CurrentVersion + 1 alongside a companion CurrentVersion unknown-property closed-DTO never-write check. (automated control)
- **Boundary:** Applies to every versioned closed-DTO file format (cfdw-assistant, project store, run manifests) enforcing Ruling 206 never-write.
- **Confidence:** v
- **From:** drm-0011 / p16

### EXHAUSTIVE-CONTRACT-INVENTORY-REGISTRATION
- **Signature:** EXHAUSTIVE-CONTRACT-INVENTORY-REGISTRATION
- **Control:** Exhaustive contract-kind example validation + compiled-IL getter reader audit failing closed whenever any AssistantProposalKind or DTO property lacks a reader or schema-valid example. (automated control)
- **Boundary:** Applies whenever a new LLM response contract or DTO field is added under AssistantResponseContracts / AssistantContractInventory.
- **Confidence:** v
- **From:** drm-0011 / p17

### PRE-STAGING-REFUSAL-PRECEDENCE
- **Signature:** PRE-STAGING-REFUSAL-PRECEDENCE
- **Control:** Evaluate operating-envelope speed and angle refusals across every sweep point before checking staged document state or writing any run folder. (automated control)
- **Boundary:** Applies to multi-point batch/sweep CLI and Studio runners that wrap single-point planners.
- **Confidence:** v
- **From:** drm-0011 / p18
