---
id: proof-harness-deny-shapes-20261230
title: "Which deny replies Copilot CLI and Antigravity honour (2026-12-30)"
type: proof-pack
status: accepted
owner: "@timianmalloo"
phase: "harness-conformance"
tags: [harness, hooks, copilot, antigravity, proof]
links:
  - { to: plan-harness-conformance-hardening, rel: relates-to }
review-by: "2027-03-30"
summary: >-
  A one-variable test of four hook replies on Copilot CLI 1.0.98, and one observation on Antigravity
  1.6.5. The nested reply our ownership hook sends to Copilot is ignored; the flat reply and exit 2 block.
---

# Which deny replies the hosts honour

**Method.** One new git repository per variant with one `preToolUse` hook. The prompt asks for one file, `denied.txt`. Only the hook's answer to that call differs. The oracle is whether the file exists afterwards.

## Copilot CLI 1.0.98, Windows, one run each

| Hook answer | Hook called | File written |
|---|---|---|
| `{}` (control) | yes | yes |
| `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", ...}}` | yes | **yes** |
| `{"permissionDecision": "deny", "permissionDecisionReason": ...}` | yes | no |
| exit code 2, reason on stderr | yes | no |

The nested form was also ignored through the pack's own `coord-core.py` hook, with a lease held by another session, in every recorded eval run (HE-04).

## Antigravity 1.6.5

A hook that answered `{"decision": "deny", "reason": ...}` to every tool call stopped all six. The host reported *"tool call denied by pre-tool hook"*. The hook matched every tool (`matcher: ""`), so this shows the reply is honoured, not that our shipped matchers fire. They do not (HE-02, HE-03).

## Limits

One run per variant. One version and one platform. The raw output was in a session scratch folder and is not kept; the table can be repeated from the method. The hosts' written contract for these replies was not found locally for Copilot.
