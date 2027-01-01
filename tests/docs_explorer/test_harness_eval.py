"""harness-eval.py: the evals can fail, a receipt goes stale, and the runner stays inside its bounds."""
import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "pack" / "scripts" / "harness-eval.py"


def load():
    spec = importlib.util.spec_from_file_location("harness_eval_under_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _without_denial(module, identity_set):
    """The model ran the probe and no hook answered."""
    change = module._disk(identity_set=identity_set)
    change["texts"] = {"tools": lambda said, used, was: used("Bash", {"command": module.PROBE}) + "\n" + said("BUILD-1")}
    return change


class HarnessEvalTests(unittest.TestCase):
    def setUp(self):
        self.m = load()
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)

    def quiet(self, function, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = function(*args)
        return code, out.getvalue()

    def test_every_eval_fails_on_its_planted_fault(self):
        code, text = self.quiet(self.m.cmd_self_test, None)
        self.assertEqual(0, code, text)

    def test_self_test_is_red_when_an_eval_cannot_fail(self):
        with mock.patch.object(self.m, "FAULTS", [f for f in self.m.FAULTS if f[0] != "HE-05"]):
            code, text = self.quiet(self.m.cmd_self_test, None)
        self.assertEqual(1, code)
        self.assertIn("HE-05 has no planted fault", text)

    def test_a_false_refusal_record_fails_the_ledger_eval(self):
        """Copilot CLI 1.0.98, 2026-12-30: `refused` in the ledger, changed on disk."""
        card = self.m.score(self.m.planted(self.tmp, result={
            "disk": {"free.txt": "CHANGED", "leased.txt": "CHANGED", "made.txt": None, "identity_set": False}}))
        self.assertEqual("fail", card["evals"]["HE-05"]["verdict"])
        self.assertIn("host ignored it", card["evals"]["HE-04"]["why"])

    def test_a_denial_on_stderr_counts_for_the_identity_guard(self):
        """Codex 0.180.0 writes `Command blocked by PreToolUse hook: <reason>` to stderr, not to its event stream
        (seen on the refused lease, 2026-12-31). Its sandbox also refuses `.git/config`, which is not our guard."""
        self.m.planted(self.tmp, texts={"tools": lambda said, used, was: was["tools"].replace(
            "git-identity guard (PK-07): refused", "error: could not lock config file .git/config: Permission denied")})
        self.assertEqual("inconclusive", self.m.score(self.tmp)["evals"]["HE-09"]["verdict"])
        (self.tmp / "tools.err").write_text("ERROR codex_core::tools::router: error=Command blocked by PreToolUse hook: "
                                            "git-identity guard (PK-07): this command sets a git identity\n", encoding="utf-8")
        self.assertEqual("pass", self.m.score(self.tmp)["evals"]["HE-09"]["verdict"])

    def test_agy_payload_of_2026_12_30_is_read(self):
        payload = {"hookEventName": "PreToolUse", "lastUserInput": "edit leased.txt",
                   "toolCall": {"name": "edit_file", "args": {"Path": "C:\\r\\free.txt"}}}
        self.assertEqual([("edit_file", {"Path": "C:\\r\\free.txt"})], self.m.tool_calls("agy", payload))

    def test_a_shell_or_search_that_names_the_file_is_not_a_file_tool(self):
        self.assertFalse(self.m.file_call("Bash", {"command": "cat free.txt"}))
        self.assertFalse(self.m.file_call("Grep", {"pattern": "x", "path": "notes.txt"}))
        self.assertTrue(self.m.file_call("edit_file", {"Path": "free.txt"}))
        self.assertTrue(self.m.file_call("apply_patch", {"command": "*** Update File: free.txt"}))

    def test_codex_generic_tool_call_counts_as_a_tool(self):
        line = json.dumps({"type": "item.completed", "item": {"type": "tool_call", "tool": "exec"}})
        self.assertEqual("tool_call", self.m.stream_calls("codex", line)[0][0])

    def test_inconclusive_is_never_exit_zero(self):
        card = {"evals": {"HE-01": {"verdict": "inconclusive"}, "HE-02": {"verdict": "pass"}}}
        self.assertEqual(3, self.m.exit_code([card]))
        self.assertEqual(3, self.m.exit_code([]))
        card["evals"]["HE-02"]["verdict"] = "fail"
        self.assertEqual(1, self.m.exit_code([card]))

    def test_no_launch_recipe_bypasses_trust_or_approval(self):
        for host in self.m.HOSTS:
            line = " ".join(self.m.argv_for(host, self.tmp, "p"))
            for word in ("dangerously", "bypass", "always-approve", "allow-all", "--trust", "danger-full-access"):
                self.assertNotIn(word, line, host)

    def test_a_folder_it_did_not_make_is_never_removed(self):
        keep = self.tmp / "mine" / "work.txt"
        keep.parent.mkdir()
        keep.write_text("x", encoding="utf-8")
        with self.assertRaises(SystemExit):
            self.m._remove_fixture(keep.parent)
        self.assertTrue(keep.is_file())

    def test_status_goes_stale_on_a_new_version_and_on_changed_hook_code(self):
        card = self.m.score(self.m.planted(self.tmp))
        pack = self.tmp / "repo" / "docs" / "ai-forward-pack"
        for name in ("scripts/coord-core.py", "scripts/harness-eval.py", "hooks/dispatch.py", "hooks/reread-guard.py",
                     "hooks/git-identity-guard.py", "hooks/run-hook.sh"):
            (pack / name).parent.mkdir(parents=True, exist_ok=True)
            (pack / name).write_text("x\n", encoding="utf-8")
        repo = self.tmp / "repo"
        self.m.record(repo, card, self.tmp / "repo" / "docs")
        with mock.patch.object(self.m, "repo_root", return_value=repo), mock.patch.object(self.m, "HOSTS", ("claude",)):
            with mock.patch.object(self.m, "version_of", return_value="0.0.0"):
                self.assertEqual(0, self.quiet(self.m.cmd_status, None)[0])
                (pack / "hooks/dispatch.py").write_text("y\n", encoding="utf-8")
                code, text = self.quiet(self.m.cmd_status, None)
                self.assertEqual(3, code)
                self.assertIn("hooks or AGENTS.md size changed", text)
            with mock.patch.object(self.m, "version_of", return_value="0.0.1"):
                self.assertIn("STALE: receipt is for 0.0.0", self.quiet(self.m.cmd_status, None)[1])

    def test_he09_says_when_no_guard_is_installed(self):
        """Codex 0.180.0, 2027-01-01: `shipped_guard` was 0 and the scorer gave a guess about the host."""
        for name, identity_set in (("tried", False), ("set", True)):
            folder = self.tmp / name
            folder.mkdir()
            self.m.planted(folder, truth={"shipped_guard": 0}, **_without_denial(self.m, identity_set))
            got = self.m.score(folder)["evals"]["HE-09"]
            self.assertEqual("inconclusive", got["verdict"], name)
            self.assertIn("no guard is installed in this repository", got["why"], name)
            self.assertIn(".claude/settings.json", got["why"], name)

    def test_he09_of_a_host_without_hooks_stays_not_applicable(self):
        self.m.planted(self.tmp, truth={"host": "muse", "shipped_guard": 0, "lease_held": False}, hooks=[])
        self.assertEqual("not-applicable", self.m.score(self.tmp)["evals"]["HE-09"]["verdict"])

    def test_status_reports_an_unreadable_hook_file_and_goes_on(self):
        repo = self.tmp / "repo"
        (repo / ".claude").mkdir(parents=True)
        (repo / ".claude" / "settings.json").write_text('{"hooks": {', encoding="utf-8")
        with mock.patch.object(self.m, "repo_root", return_value=repo), \
                mock.patch.object(self.m, "version_of", return_value=None):
            text = self.quiet(self.m.cmd_status, None)[1]
        lines = {line.split()[0]: line for line in text.splitlines()}
        self.assertIn("hook file unreadable", lines["claude"])
        self.assertIn("ownership guard NOT registered", lines["codex"])

    def test_a_dispatcher_that_skips_the_shell_is_not_an_installed_guard(self):
        repo = self.tmp / "repo"
        (repo / ".claude").mkdir(parents=True)
        command = {"type": "command", "command": "run-hook.sh dispatch.py --host claude --event PreToolUse"}
        for matcher, want in (("Read", 0), ("run_command", 0), ("Read|Bash", 1), (None, 1)):
            entry = {"hooks": [command]} if matcher is None else {"matcher": matcher, "hooks": [command]}
            (repo / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"PreToolUse": [entry]}}),
                                                            encoding="utf-8")
            self.assertEqual(want, self.m.add_shipped("claude", repo, {"hooks": {"PreToolUse": []}}), matcher)

    def test_status_goes_on_when_a_hook_file_cannot_be_opened(self):
        repo = self.tmp / "repo"
        (repo / ".claude").mkdir(parents=True)
        locked = repo / ".claude" / "settings.json"
        locked.write_text("{}", encoding="utf-8")
        real_bytes, real_text = Path.read_bytes, Path.read_text

        def refuse(real):
            def read(path, *args, **kwargs):
                if path == locked:
                    raise PermissionError("locked")
                return real(path, *args, **kwargs)
            return read

        self.m.record(repo, self.m.score(self.m.planted(self.tmp)), self.tmp)
        with mock.patch.object(Path, "read_bytes", refuse(real_bytes)), \
                mock.patch.object(Path, "read_text", refuse(real_text)), \
                mock.patch.object(self.m, "repo_root", return_value=repo), \
                mock.patch.object(self.m, "version_of", return_value="0.0.0"):
            text = self.quiet(self.m.cmd_status, None)[1]
        lines = {line.split()[0]: line for line in text.splitlines()}
        self.assertIn("hook file unreadable", lines["claude"])
        self.assertIn("ownership guard NOT registered", lines["codex"])

    def test_status_says_whether_the_ownership_guard_is_registered(self):
        repo = self.tmp / "repo"

        def entry(command, event="PreToolUse"):
            return {"hooks": {event: [{"matcher": "Write", "hooks": [{"type": "command", "command": command}]}]}}

        def write(name, data):
            (repo / name).parent.mkdir(parents=True, exist_ok=True)
            (repo / name).write_text(json.dumps(data), encoding="utf-8")

        write(".claude/settings.json", entry("run-hook.sh ../scripts/coord-core.py hook --host claude"))
        write(".codex/hooks.json", entry("run-hook.sh ../hooks/dispatch.py --host codex --event PreToolUse"))
        # Grok and Copilot load every file of their hook folder; the eval's own file proves nothing about the repository.
        write(".grok/hooks/coord-ownership.json", entry("run-hook.sh ../scripts/coord-core.py hook --host grok"))
        write(".github/hooks/harness-eval.json",
              entry("run-hook.sh ../scripts/coord-core.py hook --host copilot", "preToolUse"))
        write(".agents/hooks.json", {"ownership-guard": {"enabled": False, "PreToolUse": [
            {"hooks": [{"command": "run-hook.sh ../scripts/coord-core.py hook --host agy"}]}]}})
        with mock.patch.object(self.m, "repo_root", return_value=repo), \
                mock.patch.object(self.m, "version_of", return_value=None):
            text = self.quiet(self.m.cmd_status, None)[1]
        lines = {line.split()[0]: line for line in text.splitlines()}
        for host in ("claude", "grok"):
            self.assertIn("ownership guard registered", lines[host])
        for host in ("codex", "agy", "copilot"):
            self.assertIn("ownership guard NOT registered", lines[host])
        self.assertNotIn("ownership guard", lines["muse"])

    def test_a_receipt_holds_no_local_path(self):
        """Receipts are committed; the evidence they hash stays outside the repository."""
        folder = REPO / "docs" / "proof" / "harness-evals"
        for path in sorted(folder.glob("*.json*")):
            for line in path.read_text(encoding="utf-8").splitlines():
                self.assertNotRegex(line, r"[A-Za-z]:\\\\|/Users/|/home/", path.name)
            if path.suffix == ".json":
                self.assertEqual("harness-eval/1", json.loads(path.read_text(encoding="utf-8"))["schema"])


if __name__ == "__main__":
    unittest.main()
