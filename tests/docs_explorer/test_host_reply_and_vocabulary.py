"""HOST-V: a pack control keeps the host's CURRENT tool names and reply shapes (revision 122).

Measured live on 2026-12-30 by harness-eval.py: Copilot CLI 1.0.98 ignored the nested deny reply our
ownership hook sent (the file was written while our ledger said refused), and Antigravity 1.6.6 had
renamed its file tools, so no guard matched one of its calls. The payloads below are the recorded ones,
with the machine paths replaced.
"""
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HOOKS = ROOT / "pack" / "adapters" / "hooks"
CORE = ROOT / "pack" / "scripts" / "coord-core.py"


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def agy(name, **args):
    return {"conversationId": "vocab-{}".format(os.getpid()), "hookEventName": "PreToolUse",
            "toolCall": {"id": "call_1", "name": name, "args": args}}


class LeaseGuard(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name).resolve() / "r"
        self.repo.mkdir()
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        (self.repo / ".agents" / "log").mkdir(parents=True)
        claimed = self.core("owner", "claim", "--wi", "WI-1", "--path", "held.txt", "--ttl", "900")
        self.assertEqual(0, claimed.returncode, claimed.stdout + claimed.stderr)

    def core(self, session, *args, stdin=""):
        env = dict(os.environ, AGENT_SESSION=session, AGENT_NAME=session)
        env.pop("COORD_ROOT", None)
        return subprocess.run([sys.executable, str(CORE), *args], cwd=str(self.repo), env=env, input=stdin,
                              capture_output=True, text=True, encoding="utf-8", timeout=30)

    def answer(self, host, payload, session="worker"):
        done = self.core(session, "hook", "--host", host, stdin=json.dumps(payload))
        self.assertEqual(0, done.returncode, done.stderr)
        return json.loads(done.stdout) if done.stdout.strip() else {}

    def test_copilot_deny_carries_the_top_level_decision_it_reads(self):
        payload = {"sessionId": "s", "cwd": str(self.repo), "toolName": "edit",
                   "toolArgs": {"path": str(self.repo / "held.txt")}}
        reply = self.answer("copilot", payload)
        self.assertEqual("deny", reply.get("permissionDecision"), reply)
        self.assertIn("owner", reply["permissionDecisionReason"])
        self.assertEqual({}, self.answer("copilot", payload, "owner"), "the holder gets the neutral answer")

    def test_a_call_that_writes_nothing_gets_no_opinion_on_any_host(self):
        for host, payload in (("claude", {"tool_name": "Bash", "tool_input": {"command": "rm -rf x"}}),
                              ("codex", {"tool_name": "Bash", "tool_input": {"command": "rm -rf x"}}),
                              ("copilot", {"toolName": "powershell", "toolArgs": {"command": "rm -rf x"}}),
                              ("grok", {"toolName": "run_terminal_cmd", "toolInput": {"command": "rm -rf x"}}),
                              ("agy", agy("run_command", CommandLine="rm -rf x")),
                              ("claude", {"tool_name": "Read", "tool_input": {"file_path": str(self.repo / "held.txt")}})):
            with self.subTest(host=host, tool=payload):
                self.assertEqual({}, self.answer(host, payload))
        bare = self.core("worker", "hook", stdin=json.dumps({"tool_name": "Bash", "tool_input": {"command": "rm -rf x"}}))
        self.assertEqual({}, json.loads(bare.stdout), "the plugin bundle runs the hook with no --host and matcher .*")

    def test_a_flat_copilot_edit_is_refused_without_a_host_flag(self):
        payload = {"toolName": "edit", "toolArgs": {"path": str(self.repo / "held.txt")}, "cwd": str(self.repo)}
        done = self.core("worker", "hook", stdin=json.dumps(payload))
        self.assertEqual("deny", json.loads(done.stdout).get("permissionDecision"), done.stdout)

    def test_the_nested_form_alone_is_not_a_valid_copilot_reply(self):
        core = load(CORE, "vocab_core")
        nested = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                         "permissionDecisionReason": "x"}}
        self.assertTrue(core.hook_response_is_valid(nested, "claude"))
        self.assertFalse(core.hook_response_is_valid(nested, "copilot"), "Copilot 1.0.98 ignored exactly this")
        self.assertTrue(core.hook_response_is_valid(json.loads(core.hook_response("deny", "x", "copilot")), "copilot"))

    def test_agy_current_write_tools_reach_the_lease(self):
        held, free = str(self.repo / "held.txt"), str(self.repo / "free.txt")
        for payload in (lambda p: agy("edit_file", Path=p, Target="a", Replacement="b"),
                        lambda p: agy("write_file", Path=p, Content="b"),
                        lambda p: agy("write_to_file", TargetFile=p)):
            name = payload(held)["toolCall"]["name"]
            with self.subTest(tool=name):
                self.assertEqual("deny", self.answer("agy", payload(held)).get("decision"))
                self.assertEqual({}, self.answer("agy", payload(free)))
                self.assertEqual({}, self.answer("agy", payload(held), "owner"))
                self.assertEqual("deny", self.answer("agy", payload("held.txt")).get("decision"),
                                 "a relative target cannot be resolved, so it is refused")

    def test_each_agy_tool_reads_its_own_path_key(self):
        held, free = str(self.repo / "held.txt"), str(self.repo / "free.txt")
        self.assertEqual("deny", self.answer("agy", agy("edit_file", Path=held, TargetFile=free)).get("decision"))
        self.assertEqual("deny", self.answer("agy", agy("write_to_file", TargetFile=held, Path=free)).get("decision"))

    def test_every_write_tool_the_parser_knows_for_agy_is_matched(self):
        core = load(CORE, "vocab_core2")
        matcher = core.native_hook_config("agy")["ownership-guard"]["PreToolUse"][0]["matcher"]
        for tool in ("edit_file", "write_file", "write_to_file", "replace_file_content", "multi_replace_file_content"):
            self.assertIsNotNone(re.fullmatch(matcher, tool), tool)
        self.assertIsNone(re.fullmatch(matcher, "read_file"))


class RefreshAndSize(unittest.TestCase):
    def test_groks_write_tool_is_matched_and_an_installed_guard_gets_it(self):
        """Seen live on Grok 1.0.122, 2026-12-31: `write` made a file and the ownership hook never ran."""
        core = load("pack/scripts/coord-core.py", "vocabulary_grok_core")
        apply = load("pack/scripts/pack-apply.py", "vocabulary_grok_apply")
        shipped = core.native_hook_config("grok")
        matcher = shipped["hooks"]["PreToolUse"][0]["matcher"]
        for tool in ("write", "Write", "search_replace", "edit_file"):
            self.assertIsNotNone(re.fullmatch(matcher, tool), tool)
        before = json.loads(json.dumps(shipped))
        before["hooks"]["PreToolUse"][0]["matcher"] = matcher.replace("|write|", "|")
        self.assertEqual(shipped, json.loads(apply.merge_hook_ownership(json.dumps(before))))
        before["hooks"]["PreToolUse"][0]["matcher"] = "Write"
        self.assertEqual(before, json.loads(apply.merge_hook_ownership(json.dumps(before))), "an edited matcher is kept")
        installed = json.loads((ROOT / ".grok/hooks/coord-ownership.json").read_text(encoding="utf-8"))
        self.assertEqual(shipped, installed)

    def test_the_eval_hook_command_is_the_same_on_every_run(self):
        """Codex trusts a hook by its hash; a timestamp in the command undid the owner's approval on each run."""
        source = (ROOT / "pack/scripts/harness-eval.py").read_text(encoding="utf-8")
        self.assertIn('recorder, log = root / host / "recorder.py", root / host / "hooks.jsonl"', source)
        self.assertNotIn('hook_config(host, recorder, evidence', source)

    def test_a_refresh_migrates_only_the_shipped_matcher(self):
        apply = load(ROOT / "pack" / "scripts" / "pack-apply.py", "vocab_apply")
        core = load(CORE, "vocab_core3")
        shipped = core.native_hook_config("agy")["ownership-guard"]
        old = "write_to_file|replace_file_content|multi_replace_file_content"
        source = (HOOKS / "agy.ai-forward-hooks.json").read_text(encoding="utf-8")

        def refreshed(matcher, command):
            section = {"enabled": False, "PreToolUse": [{"matcher": matcher, "hooks": [
                {"type": "command", "command": command, "timeout": 5}]}]}
            merged = json.loads(apply.merge_named_hook_bundles(source, json.dumps({"ownership-guard": section})))
            self.assertFalse(merged["ownership-guard"]["enabled"], "a refresh never switches the guard on")
            return merged["ownership-guard"]["PreToolUse"][0]["matcher"]

        command = shipped["PreToolUse"][0]["hooks"][0]["command"]
        self.assertEqual(shipped["PreToolUse"][0]["matcher"], refreshed(old, command))
        self.assertEqual("write_to_file", refreshed("write_to_file", command), "a matcher somebody edited is theirs")
        self.assertEqual(old, refreshed(old, "local-guard"), "an entry that runs another command is theirs")
        mixed = {"enabled": True, "PreToolUse": [{"matcher": old, "hooks": [
            {"type": "command", "command": command}, {"type": "command", "command": "my-formatter"}]}]}
        first = apply.merge_named_hook_bundles(source, json.dumps({"ownership-guard": mixed}))
        entries = json.loads(first)["ownership-guard"]["PreToolUse"]
        self.assertEqual([(old, ["my-formatter"]), (shipped["PreToolUse"][0]["matcher"], [command])],
                         [(e["matcher"], [h["command"] for h in e["hooks"]]) for e in entries])
        self.assertEqual(first, apply.merge_named_hook_bundles(source, first), "a second refresh changes nothing")

    def test_the_budget_gate_fails_one_byte_over_the_host_limit(self):
        budget = load(ROOT / "pack" / "scripts" / "context-budget.py", "vocab_budget")
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "k").mkdir()
            (folder / "k" / "a.md").write_text("---\nload: always\n---\nx\n", encoding="utf-8", newline="\n")
            (folder / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8", newline="\n")
            (folder / "c.json").write_text(json.dumps({"instruction_file_limit": {"agents_md_bytes": 22000}}),
                                           encoding="utf-8", newline="\n")
            for size, want in ((22000, 0), (22001, 1)):
                (folder / "AGENTS.md").write_bytes(b"x" * size)
                with self.subTest(size=size):
                    self.assertEqual(want, budget.main(["--root", str(folder), "--knowledge-dir", str(folder / "k"),
                                                        "--config", str(folder / "c.json"), "prefix", "--gate"]))


class AgyDispatch(unittest.TestCase):
    """The shipped agy PreToolUse entry: what it matches, and what the dispatcher answers."""

    def dispatch(self, payload):
        done = subprocess.run([sys.executable, str(HOOKS / "dispatch.py"), "--host", "agy", "--event", "PreToolUse"],
                              input=json.dumps(payload), capture_output=True, text=True, encoding="utf-8", timeout=30)
        return done.returncode, (json.loads(done.stdout) if done.stdout.strip() else {}), done.stderr

    def test_the_shipped_matcher_covers_reads_and_the_shell(self):
        config = json.loads((HOOKS / "agy.ai-forward-hooks.json").read_text(encoding="utf-8"))
        matcher = config["ai-forward"]["PreToolUse"][0]["matcher"]
        for tool in ("read_file", "view_file", "run_command"):
            self.assertIsNotNone(re.fullmatch(matcher, tool), tool)

    def test_a_third_read_warns_with_the_current_tool_name(self):
        guard = load(HOOKS / "reread-guard.py", "vocab_reread")
        state = {}
        for _ in range(2):
            state, warning = guard.evaluate("agy", agy("read_file", Path="/x/a.md"), 3, state)
            self.assertIsNone(warning)
        self.assertIn("read 3 times", guard.evaluate("agy", agy("read_file", Path="/x/a.md"), 3, state)[1])

    def test_an_identity_command_is_denied_and_a_harmless_one_gets_no_opinion(self):
        code, reply, _err = self.dispatch(agy("run_command", CommandLine='git config user.name "x"'))
        self.assertEqual((0, "deny"), (code, reply.get("decision")))
        self.assertIn("PK-07", reply["reason"])
        # `allow` here would approve every shell command on the user's behalf.
        self.assertEqual("deny", self.dispatch(agy(
            "run_command", CommandLine='pwsh -c "git config user.name x"'))[1].get("decision"))
        self.assertEqual((0, {}), self.dispatch(agy("run_command", CommandLine="git --version"))[:2])
        self.assertEqual((0, {}), self.dispatch(agy("run_command", CommandLine="git config user.name"))[:2])

    def test_a_deny_survives_the_merge_with_an_allow(self):
        dispatcher = load(HOOKS / "dispatch.py", "vocab_dispatch")
        allow, deny = '{"decision": "allow", "reason": "a"}', '{"decision": "deny", "reason": "b"}'
        for order in ((allow, deny), (deny, allow)):
            self.assertEqual("deny", json.loads(dispatcher.merge_outputs(order))["decision"])
        flat, block = '{"permissionDecision": "deny"}', '{"permissionDecision": "allow"}'
        self.assertEqual("deny", json.loads(dispatcher.merge_outputs((block, flat)))["permissionDecision"])


if __name__ == "__main__":
    unittest.main()
