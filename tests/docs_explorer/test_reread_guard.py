"""CTX-D control: the re-read guard hook warns on the third identical read in a turn and on a
paged tool output viewed whole, resets at the prompt boundary, and never blocks or breaks the
host's tool call (fail-open on every error path). The decision function is pure so the oracle
is exact; the subprocess tests pin the host contracts the configs are written to."""
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import unittest
import unittest.mock

ROOT = pathlib.Path(__file__).resolve().parents[2]
GUARD = ROOT / "pack" / "adapters" / "hooks" / "reread-guard.py"


def _load():
    spec = importlib.util.spec_from_file_location("reread_guard", GUARD)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class EvaluateTests(unittest.TestCase):
    def setUp(self):
        self.g = _load()

    def _copilot_view(self, path, state, **args):
        payload = {"sessionId": "s", "toolName": "view", "toolArgs": dict(path=path, **args)}
        return self.g.evaluate("copilot", payload, 3, state)

    def test_third_identical_read_warns_and_earlier_ones_do_not(self):
        state, w = self._copilot_view("C:/x/a.md", {})
        self.assertIsNone(w)
        state, w = self._copilot_view("C:/x/a.md", state)
        self.assertIsNone(w)
        state, w = self._copilot_view("C:/x/a.md", state)
        self.assertIsNotNone(w)
        self.assertIn("3 times", w)

    @unittest.skipUnless(os.path.normcase("A") == "a",
                         "case-folding paths is correct on Windows and WRONG on POSIX, where "
                         "a.md and A.MD are genuinely different files")
    def test_case_differing_paths_are_the_same_file_on_a_case_folding_platform(self):
        """AMENDED 2026-09-06 (CI run 34061643244). This assertion used to be unconditional,
        so it asserted Windows semantics everywhere and failed on ubuntu-latest. The guard is
        right - `os.path.normcase` folds case only where the filesystem does - and the test
        was wrong to demand folding on a platform that does not fold.
        """
        state, w = self._copilot_view("C:/x/b.md", {})
        self.assertIsNone(w)
        state, w = self._copilot_view("C:/x/b.md", state)
        self.assertIsNone(w)
        state, w = self._copilot_view("C:/x/B.MD", state)
        self.assertIsNotNone(w, "same file, different case")

    def test_paged_output_viewed_whole_warns_on_first_read(self):
        _, w = self._copilot_view("C:/t/copilot-tool-output-0abc.txt", {})
        self.assertIn("paged tool output", w)

    def test_paged_output_with_a_range_is_fine(self):
        _, w = self._copilot_view("C:/t/copilot-tool-output-0abc.txt", {}, view_range=[1, 40])
        self.assertIsNone(w)

    def test_prompt_submit_resets_the_counter(self):
        state = {"reads": {"c:\\x\\a.md": 2}}
        state, w = self.g.evaluate("copilot", {"sessionId": "s", "prompt": "next"}, 3, state)
        self.assertEqual({}, state)
        self.assertIsNone(w)

    def test_claude_payload_contract(self):
        state = {}
        for _ in range(2):
            state, w = self.g.evaluate("claude", {"hook_event_name": "PreToolUse", "tool_name": "Read",
                                                  "tool_input": {"file_path": "/x/b.md"}}, 3, state)
            self.assertIsNone(w)
        state, w = self.g.evaluate("claude", {"hook_event_name": "PreToolUse", "tool_name": "Read",
                                              "tool_input": {"file_path": "/x/b.md"}}, 3, state)
        self.assertIn("read 3 times", w)
        state, w = self.g.evaluate("claude", {"hook_event_name": "UserPromptSubmit", "prompt": "go"}, 3, state)
        self.assertEqual({}, state)

    def test_other_tools_are_ignored(self):
        state, w = self.g.evaluate("claude", {"hook_event_name": "PreToolUse", "tool_name": "Bash",
                                              "tool_input": {"command": "ls"}}, 3, {})
        self.assertEqual({}, state)
        self.assertIsNone(w)

    def test_grok_payload_contract_uses_target_file_and_camelcase(self):
        """Grok Build's PreToolUse envelope (user-guide 10-hooks.md, read 2026-09-14):
        camelCase keys, tool `read_file`, path in `toolInput.target_file`."""
        state = {}
        payload = {"hookEventName": "pre_tool_use", "hook_event_name": "PreToolUse",
                   "sessionId": "g1", "toolName": "read_file",
                   "toolInput": {"target_file": "/x/g.md"}}
        for _ in range(2):
            state, w = self.g.evaluate("grok", payload, 3, state)
            self.assertIsNone(w)
        state, w = self.g.evaluate("grok", payload, 3, state)
        self.assertIn("read 3 times", w)
        state, w = self.g.evaluate("grok", {"hook_event_name": "UserPromptSubmit"}, 3, state)
        self.assertEqual({}, state)

    def test_grok_read_alias_is_accepted(self):
        state, w = self.g.evaluate("grok", {"toolName": "Read", "toolInput": {"file_path": "/x/h.md"}}, 3, {})
        self.assertIsNone(w)
        self.assertEqual(1, state["reads"][self.g.normalize("/x/h.md")])

    def test_agy_payload_contract_uses_view_file_and_absolute_path(self):
        state = {}
        payload = {
            "conversationId": "agy1",
            "hookEventName": "PreToolUse",
            "toolCall": {"name": "view_file", "args": {"AbsolutePath": "/x/a.md"}},
        }
        for _ in range(2):
            state, w = self.g.evaluate("agy", payload, 3, state)
            self.assertIsNone(w)
        state, w = self.g.evaluate("agy", payload, 3, state)
        self.assertIn("read 3 times", w)
        state, w = self.g.evaluate("agy", {"hookEventName": "PreInvocation"}, 3, state)
        self.assertEqual({}, state)

    def test_agy_ranged_view_does_not_warn_on_paged_output(self):
        payload = {
            "conversationId": "agy1",
            "hookEventName": "PreToolUse",
            "toolCall": {
                "name": "view_file",
                "args": {"AbsolutePath": "/t/copilot-tool-output-0abc.txt", "StartLine": 1, "EndLine": 40},
            },
        }
        state, w = self.g.evaluate("agy", payload, 3, {})
        self.assertIsNone(w)


class ProcessContractTests(unittest.TestCase):
    """The shapes the host configs rely on: exit 0 always; JSON on stdout only when warning."""

    def _run(self, host, stdin):
        return subprocess.run([sys.executable, str(GUARD), "--host", host], input=stdin,
                              capture_output=True, text=True, timeout=30)

    def test_claude_warning_shape_and_exit_zero(self):
        sid = "test-{0}".format(os.getpid())
        payload = json.dumps({"session_id": sid, "hook_event_name": "PreToolUse", "tool_name": "Read",
                              "tool_input": {"file_path": "/x/c.md"}})
        self._run("claude", json.dumps({"session_id": sid, "hook_event_name": "UserPromptSubmit"}))
        for _ in range(2):
            p = self._run("claude", payload)
            self.assertEqual(0, p.returncode)
            self.assertEqual("", p.stdout.strip())
        p = self._run("claude", payload)
        self.assertEqual(0, p.returncode)
        out = json.loads(p.stdout)
        self.assertEqual("PreToolUse", out["hookSpecificOutput"]["hookEventName"])
        self.assertIn("systemMessage", out["hookSpecificOutput"])

    def test_copilot_warning_shape_uses_additional_context(self):
        sid = "test-cop-{0}".format(os.getpid())
        self._run("copilot", json.dumps({"sessionId": sid, "prompt": "reset"}))
        p = self._run("copilot", json.dumps({"sessionId": sid, "toolName": "view",
                                             "toolArgs": {"path": "/t/copilot-tool-output-0f.txt"}}))
        self.assertEqual(0, p.returncode)
        self.assertIn("additionalContext", json.loads(p.stdout))

    def test_grok_warning_shape_uses_additional_context(self):
        sid = "test-grok-{0}".format(os.getpid())
        self._run("grok", json.dumps({"sessionId": sid, "hook_event_name": "UserPromptSubmit"}))
        payload = json.dumps({"sessionId": sid, "hook_event_name": "PreToolUse", "toolName": "read_file",
                              "toolInput": {"target_file": "/x/g.md"}})
        for _ in range(2):
            p = self._run("grok", payload)
            self.assertEqual(0, p.returncode)
            self.assertEqual("", p.stdout.strip())
        p = self._run("grok", payload)
        self.assertEqual(0, p.returncode)
        out = json.loads(p.stdout)
        self.assertEqual("PreToolUse", out["hookSpecificOutput"]["hookEventName"])
        self.assertIn("additionalContext", out["hookSpecificOutput"])

    def test_agy_warning_shape_uses_decision_allow_with_reason(self):
        cid = "test-agy-{0}".format(os.getpid())
        self._run("agy", json.dumps({"conversationId": cid, "hookEventName": "PreInvocation"}))
        payload = json.dumps({
            "conversationId": cid,
            "hookEventName": "PreToolUse",
            "toolCall": {"name": "view_file", "args": {"AbsolutePath": "/x/agy.md"}},
        })
        for _ in range(2):
            p = self._run("agy", payload)
            self.assertEqual(0, p.returncode)
            # HOST-V: silence, not `allow`: the entry also carries shell commands, which must not be approved.
            self.assertEqual("", p.stdout.strip())
        p = self._run("agy", payload)
        self.assertEqual(0, p.returncode)
        out = json.loads(p.stdout)
        self.assertEqual("allow", out.get("decision"))
        self.assertIn("read 3 times", out.get("reason", ""))

    def test_fail_open_on_garbage_input(self):
        for stdin in ("", "not json", "[1,2]", "{}"):
            p = self._run("copilot", stdin)
            self.assertEqual(0, p.returncode, stdin)
            self.assertEqual("", p.stdout.strip(), stdin)


if __name__ == "__main__":
    unittest.main()


class StateIsPrivateTests(unittest.TestCase):
    """FR-092: the guard's state lived at a predictable name in the shared temp dir and was written
    through `<name>.tmp` with a plain open, so a planted link at either name redirected the write.
    It now lives in the user's own cache home, and the temp file is created exclusively."""

    def setUp(self):
        import tempfile
        self.g = _load()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.cache = pathlib.Path(self.tmp.name) / "cache"
        patcher = unittest.mock.patch.dict(os.environ, {"XDG_CACHE_HOME": str(self.cache)})
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_state_is_under_the_user_cache_not_shared_temp(self):
        path = pathlib.Path(self.g.state_path("s1"))
        self.assertEqual(self.cache / "ai-forward" / "reread-guard", path.parent)
        if os.name != "nt":
            self.assertEqual(0o700, path.parent.stat().st_mode & 0o777)

    def test_a_planted_link_at_the_old_tmp_name_is_never_written_through(self):
        path = self.g.state_path("s1")
        victim = pathlib.Path(self.tmp.name) / "victim.txt"
        victim.write_text("keep", encoding="utf-8")
        try:
            os.symlink(victim, path + ".tmp")
        except OSError:
            self.skipTest("no file symlink privilege")
        self.g.save(path, {"k": 1})
        self.assertEqual("keep", victim.read_text(encoding="utf-8"))
        self.assertEqual({"k": 1}, self.g.load(path))

    @unittest.skipIf(os.name == "nt", "POSIX ownership and mode bits")
    def test_a_group_writable_state_dir_is_refused(self):
        base = self.cache / "ai-forward" / "reread-guard"
        base.mkdir(parents=True)
        base.chmod(0o777)
        self.assertIsNone(self.g.state_path("s1"))
        self.g.save(None, {"k": 1})   # no private dir: nothing is saved, nothing raises
