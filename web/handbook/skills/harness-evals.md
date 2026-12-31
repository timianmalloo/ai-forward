# Check that each harness still honours the pack

Use this skill to ask every installed coding harness, live, whether instructions load, hooks fire, refusals hold, skills open and usage is recorded.

## When to use it

Use `harness-evals` after a harness updates, before a run that spans several harnesses, and before a pack release.

## What you need

You need the harness command-line tools installed and signed in. Codex, Grok and Muse also need you to trust the fixture folders once. A run uses your own quota: two short sessions for each harness.

## Try it

Slash-command harnesses:

```text
/harness-evals Has anything changed since the last receipts?
```

Codex equivalent:

```text
$harness-evals Has anything changed since the last receipts?
```

## What happens

The skill compares installed versions with the recorded receipts, which costs nothing. If you ask for a run, it builds throwaway fixture repositories with random values, starts two sessions for each harness, and computes the verdicts from files and hook records.

## What you get

Illustrative artifact shape:

```text
docs/proof/harness-evals/copilot.json
FAIL  HE-04  a refused write does not happen
      the leased file was changed; the hook answered deny and the host ignored it
```

## Review before continuing

An inconclusive result is not a pass. Read why, and what would settle it. Two evals depend on a model's answer, so repeat them once before calling a change a regression.

## Tips and recovery

If no hook ran, run the script's `trust` command and follow the step it prints for that harness. Only you can grant trust.

## Where to go next

Use [investigate](#skill-investigate) for a failure, or [dream](#skill-dream) when the same kind of failure returns.
