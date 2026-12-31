"""The controls dream drm-0011 asked for (approved 2026-12-31, revision 124), one class per proposal."""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time
import types
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HOOKS = REPO / "pack" / "adapters" / "hooks"
SCRIPTS = REPO / "pack" / "scripts"


def load(path, name):
    if str(path.parent) not in sys.path:
        sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(name, str(path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


HEREDOC = "python3 - <<'EOF'\nprint(1)\nEOF"
PIPED = "python3 gate.py | tail -1 && git add a && git commit -m 'x'"


class ShellShapeTests(unittest.TestCase):
    """p11: CT27 was prose here and a tested hook in CFD-Workbench. The cases are CFD's own."""

    CASES = [
        (HEREDOC, True), ("cat > f.txt <<EOF\nx\nEOF\n", True), ("cat <<-END\n\tx\n\tEND", True),
        ("echo $((1 << 3))", False), ("git commit -m \"a << b\"", False), ("grep x <<< \"$var\"", False),
        ("cat <<EOF with no terminator line", False), ("ls -la", False),
        (PIPED, True), ("a | tail -1 && git push", True), ("a | tail -1 && git -C /x commit -m m", True),
        ("set -o pipefail; a | tail && git commit -m x", False),
        ("set -euo pipefail\na | tail && git commit -m x", False),
        ("git commit -m \"a | b\"", False), ("grep 'x\\|y' f && git commit -m m", False),
        ("a | head; git commit -m m", False), ("a | head\ngit commit -m m", False),
        ("git diff --cached --quiet || git commit -m m", False), ("a | b || git commit -m m", False),
        ("a > f 2>&1 && git commit -m m", False), ("x=$(a | b) && git commit -m m", False),
        ("a | tail -1 && echo done", False), ("echo 'unclosed | && git commit", False),
        # An independent reviewer's cases (2026-12-31). False refusals:
        ("pytest | tail -5 # show the end\ngit commit -m x", False), ("ls | head;\ngit commit -m x", False),
        ("printf 'msg' | git commit -F -", False), ("git log | grep git commit", False),
        ("ls | wc -l # don't stop\ngit commit -m x", False), ("a | b && echo git commit", False),
        ("a |& tee f; b && git push", False), ("(a | b); git commit -m x", False),
        ("x=\"$(a | b)\" && git commit -m x", False), ("bash -o pipefail -c 'a | b && git push'", False),
        ("grep -c '<<EOF' f\nls", False),
        ("test -n \"$(grep \"x | y\" f)\" && git commit -m m", False), ("x=${y#z|w} && git commit -m m", False),
        ("`a | b` && git commit -m m", False), ("git commit -m 'explain <<EOF use\n\nEOF\n'", False),
        ("diff <(a | b) c && git commit -m m", False), ("echo \"it's\" && git commit -m m", False),
        # Bypasses:
        ("git commit -m \"$(cat <<'EOF'\nit's a message\nEOF\n)\"", True), ("x=$(cat <<EOF\nx\nEOF\n)", True),
        ("x=$(date); gate | tail -1 && git commit -m x", True), ("(cd x && ls)\ngate | tail -1 && git commit -m x", True),
        ("gate |\n tail -1 && git commit -m x", True), ("gate | tail &&\n git commit -m x", True),
        ("set +o pipefail; gate | tail && git commit -m x", True), ("{ gate | tail; } && git commit -m x", True),
        ("(gate | tail) && git commit -m x", True), ("a | b && git --git-dir .git commit -m x", True),
        ("a | b && c && git push", True), ("bash -c 'gate | tail && git commit -m x'", True),
        ("bash -lc 'gate | tail && git commit -m x'", True), ("gate | tail && /usr/bin/git commit -m x", True),
        ("gate | tail && git.exe push", True), ("gate 2>&1 | tail && git commit -m x", True),
        ("gate | tail && X=1 git commit -m x", True), ("gate | tail && (git commit -m x)", True),
        ("cat <<\\EOF\nx\nEOF", True), ("cat <<'MY-END'\nx\nMY-END", True),
    ]

    def test_a_large_command_is_judged_quickly(self):
        guard = load(HOOKS / "shell-shape-guard.py", "shell_shape_guard")
        for text in ("git commit -m '" + "a | b && " * 60000 + "'", "x <<\n" * 20000 + "git | y",
                     "cat <<END\n" * 20000, "echo " + "$a" * 60000 + " | git", "echo " + "\\a" * 60000 + " | git",
                     "$(" * 60000 + " | git"):
            started = time.perf_counter()
            guard.evaluate("claude", self.payload("claude", text))
            self.assertLess(time.perf_counter() - started, 3.0, text[:20])

    def test_copilot_arguments_sent_as_text_are_read(self):
        guard = load(HOOKS / "shell-shape-guard.py", "shell_shape_guard")
        payload = {"toolName": "bash", "toolArgs": json.dumps({"command": HEREDOC})}
        self.assertIsNotNone(guard.evaluate("copilot", payload))
        self.assertIsNone(guard.evaluate("copilot", {"toolArgs": "{not json"}))
        self.assertIsNone(guard.evaluate("copilot", {"toolArgs": "[1]"}))

    @staticmethod
    def payload(host, command):
        return {"claude": {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}},
                "codex": {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}},
                "grok": {"hookEventName": "PreToolUse", "toolInput": {"command": command}},
                "copilot": {"toolName": "bash", "toolArgs": {"command": command}},
                "agy": {"toolCall": {"name": "run_command", "args": {"CommandLine": command}}}}[host]

    def test_every_recorded_shape_is_judged(self):
        guard = load(HOOKS / "shell-shape-guard.py", "shell_shape_guard")
        for command, refused in self.CASES:
            with self.subTest(command=command):
                self.assertIs(refused, guard.evaluate("claude", self.payload("claude", command)) is not None)

    def test_the_dispatcher_refuses_on_every_host_and_is_silent_otherwise(self):
        events = {"claude": "PreToolUse", "codex": "PreToolUse", "grok": "PreToolUse", "copilot": "preToolUse",
                  "agy": "PreToolUse"}
        env = {k: v for k, v in os.environ.items() if k != "AGENT_SESSION"}
        for host, event in events.items():
            for command, refused in ((HEREDOC, True), ("ls -la", False)):
                with self.subTest(host=host, refused=refused):
                    done = subprocess.run([sys.executable, str(HOOKS / "dispatch.py"), "--host", host, "--event", event],
                                          input=json.dumps(self.payload(host, command)), env=env, cwd=str(REPO),
                                          capture_output=True, text=True, encoding="utf-8", timeout=60)
                    if host == "agy":
                        self.assertEqual(0, done.returncode)
                        self.assertEqual("deny" if refused else None,
                                         json.loads(done.stdout or "{}").get("decision"))
                    elif host == "codex":
                        reply = json.loads(done.stdout or "{}").get("hookSpecificOutput", {})
                        self.assertEqual((0, "deny" if refused else None),
                                         (done.returncode, reply.get("permissionDecision")))
                    else:
                        self.assertEqual(2 if refused else 0, done.returncode, done.stderr)
                    if refused:
                        self.assertIn("CT27", done.stdout + done.stderr)


    def test_codex_reads_one_denial_when_both_guards_refuse(self):
        """Two hooks answer in one process; the host parses one object, so the decision must stay `deny`."""
        command = "a | tail -1 && git -c user.name=x commit -m m"
        done = subprocess.run([sys.executable, str(HOOKS / "dispatch.py"), "--host", "codex", "--event", "PreToolUse"],
                              input=json.dumps(self.payload("codex", command)), cwd=str(REPO), capture_output=True,
                              text=True, encoding="utf-8", timeout=60)
        reply = json.loads(done.stdout)["hookSpecificOutput"]
        self.assertEqual(("PreToolUse", "deny"), (reply["hookEventName"], reply["permissionDecision"]))
        self.assertIn("PK-07", reply["permissionDecisionReason"])
        self.assertIn("CT27", reply["permissionDecisionReason"])


class RefusalNotHonouredTests(unittest.TestCase):
    """p1: the ledger said `refused` while the host wrote the file anyway, and nothing noticed."""

    def setUp(self):
        self.core = load(SCRIPTS / "coord-core.py", "coord_core_refusals")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name).resolve()
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True, capture_output=True)
        self.root = self.repo / ".agents"
        self.core.append_event(self.root, self.core.make_event("claim", "b", "b", "WI-1", "x.py", time.time()))
        self.write = {"hook_event_name": "PreToolUse", "tool_name": "Write", "cwd": str(self.repo),
                      "tool_input": {"file_path": str(self.repo / "x.py")}}

    def hook(self):
        self.core.cmd_hook(self.root, "a", "a", time.time(), json.dumps(self.write), repo=str(self.repo),
                           host="claude", cwd=str(self.repo))

    def after(self, event="PostToolUse", **extra):
        payload = dict(self.write, hook_event_name=event, **extra)
        env = dict(os.environ, AGENT_SESSION="a", AGENT_NAME="a", COORD_ROOT=str(self.root))
        env.pop("AGENT_HOST", None)
        done = subprocess.run([sys.executable, str(HOOKS / "heartbeat.py"), "--host", "claude", "--event", event],
                              input=json.dumps(payload), env=env, cwd=str(self.repo), capture_output=True, text=True,
                              timeout=60)
        self.assertEqual((0, ""), (done.returncode, done.stdout), done.stderr)
        return [row["kind"] for row in self.core.read_decisions(self.root)]

    def test_a_refused_write_that_happened_is_recorded_once(self):
        self.hook()
        self.assertEqual(["refused", "refusal-not-honoured"], self.after())
        self.assertEqual(["refused", "refusal-not-honoured"], self.after())

    def test_an_allowed_write_or_a_failed_call_or_an_event_before_the_call_is_not(self):
        self.hook()
        self.assertEqual(["refused"], self.after(event="PreToolUse"))
        self.assertEqual(["refused"], self.after(toolResult={"resultType": "denied"}))
        self.core.append_event(self.root, self.core.make_event("release", "b", "b", "WI-1", "x.py", time.time()))
        self.hook()
        self.assertEqual(["refused", "allowed"], self.after())

    def test_a_refused_claim_then_a_granted_one_is_no_dishonoured_refusal(self):
        env = dict(os.environ, AGENT_SESSION="a", AGENT_NAME="a")
        env.pop("COORD_ROOT", None)

        def claim():
            return subprocess.run([sys.executable, str(SCRIPTS / "coord-core.py"), "claim", "--wi", "W", "--path", "x.py"],
                                  cwd=str(self.repo), env=env, capture_output=True, timeout=60).returncode
        self.assertEqual(3, claim())
        subprocess.run([sys.executable, str(SCRIPTS / "coord-core.py"), "check", "x.py"], cwd=str(self.repo), env=env,
                       capture_output=True, timeout=60)
        self.core.append_event(self.root, self.core.make_event("release", "b", "b", "WI-1", "x.py", time.time()))
        self.assertEqual(0, claim())
        self.assertEqual(["refused", "refused"], self.after())

    def test_a_linked_worktree_is_covered(self):
        git = ["git", "-C", str(self.repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
        subprocess.run(git + ["commit", "-q", "--allow-empty", "-m", "x"], check=True, capture_output=True)
        with tempfile.TemporaryDirectory() as parent:
            tree = Path(parent).resolve() / "wt"
            subprocess.run(git + ["worktree", "add", "-q", str(tree)], check=True, capture_output=True)
            self.write = dict(self.write, cwd=str(tree), tool_input={"file_path": str(tree / "x.py")})
            self.core.cmd_hook(self.root, "a", "a", time.time(), json.dumps(self.write), repo=str(tree),
                               host="claude", cwd=str(tree))
            self.assertEqual(["refused", "refusal-not-honoured"], self.after())
            subprocess.run(git + ["worktree", "remove", "--force", str(tree)], check=True, capture_output=True)

    def test_metrics_reports_the_count(self):
        self.hook()
        self.after()
        env = dict(os.environ, AGENT_SESSION="a")
        env.pop("COORD_ROOT", None)
        done = subprocess.run([sys.executable, str(SCRIPTS / "coord-core.py"), "metrics", "--json"], env=env,
                              cwd=str(self.repo), capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(1, json.loads(done.stdout)["refusals_not_honoured"], done.stdout)


class RegisterGrammarTests(unittest.TestCase):
    """p4: the miner knew one entry grammar, read 0 classes from about 450, and printed the 0 as a count."""

    def setUp(self):
        self.dream = load(SCRIPTS / "dream.py", "dream_grammar")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "docs" / "lessons" / "defect-classes.md"
        self.path.parent.mkdir(parents=True)

    def parse(self, text):
        self.path.write_text(text, encoding="utf-8")
        return self.dream.parse_defect_classes(str(self.path))

    def test_each_grammar_yields_its_entry(self):
        for text, want in (
                ("### CTX-S - a shape\n- **Signature:** sig\n- **Status:** `controlled`\n", ("CTX-S", "controlled")),
                ("| **E2E-A** | Field lost | sig | why | control | `uncontrolled` |\n", ("E2E-A", "uncontrolled")),
                ("## 2026-12-28 \u00b7 STL-TIP-COLLISION\n\nbody\n", ("STL-TIP-COLLISION", "unknown")),
                ("**TIMER-IN-FRAME \u00b7 2026-12-07 \u00b7 Open (control written) \u00b7 text.** body\n", ("TIMER-IN-FRAME", "open")),
                ("| RAW-LOG-PATTERN \u00b7 A rule misses files | Swept. |\n", ("RAW-LOG-PATTERN", "unknown")),
                ("## CO-UI-READY \u00b7 Launch success\n", ("CO-UI-READY", "unknown")),
                ("**DATA-E recurrence \u00b7 Validation detached.**\n", ("DATA-E", "unknown"))):
            with self.subTest(text=text):
                self.assertEqual([want], [(c["id"], c["status"]) for c in self.parse(text)])

    def test_prose_and_repeats_add_nothing(self):
        found = self.parse("### CTX-S - a shape\n- **Status:** `controlled`\n**DONE (rung 2, automated).** x\n"
                           "**Class \u2192 sweep:** y\n**CTX-S recurrence:** again\n")
        self.assertEqual(["CTX-S"], [c["id"] for c in found])

    def test_a_full_register_that_yields_nothing_stops_the_run(self):
        self.path.write_text("- an entry in a fourth grammar\n" * 60, encoding="utf-8")
        done = subprocess.run([sys.executable, str(SCRIPTS / "dream.py"), "--root", self.tmp.name, "run"],
                              capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(3, done.returncode, done.stdout + done.stderr)
        self.assertIn("0 classes", done.stderr)
        self.assertFalse((Path(self.tmp.name) / "docs" / "dreams").exists())
        self.assertEqual([], self.parse("# Register\n\nNo entries yet.\n"))

    def test_a_register_that_is_mostly_unread_stops_the_run(self):
        with self.assertRaises(self.dream.UnreadRegister):
            self.parse("### CTX-S - a shape\n" + "".join("- LOST-{} : text\n".format(n) for n in range(200)))

    def test_a_small_register_with_other_ids_in_it_is_read(self):
        found = self.parse("### CTX-A - a shape\n- ADR-0014 cited\n- RFC-9457 cited\n| ADR-0014 | a title |\n")
        self.assertEqual(["CTX-A"], [c["id"] for c in found])

    def test_our_own_register_is_read_whole(self):
        text = (REPO / "docs/lessons/defect-classes.md").read_text(encoding="utf-8")
        ids = {c["id"] for c in self.dream.parse_defect_classes(str(REPO / "docs/lessons/defect-classes.md"))}
        self.assertLessEqual({"PACK-O", "E2E-A", "WT-A", "HOST-V"}, ids)
        self.assertGreater(len(ids), text.count("\n### ") * 0.9)


class ReviewFenceTests(unittest.TestCase):
    """p10: the author's own model cleared the work, and the join recorded nothing about it."""

    def setUp(self):
        self.join = load(SCRIPTS / "conductor-join.py", "conductor_join_review")
        self.contract = {"load_bearing": ["src/core/**"]}

    def fence(self, author, reviewer, changed=("src/core/a.py",), contract=None):
        tracked = {"src/core/a.py", "auth/k.py", "docs/a.md"}
        j = types.SimpleNamespace(paths=lambda verb, *_args: tracked if verb == "ls-files" else set(changed), git=None)
        args = types.SimpleNamespace(branch="b", cont=False, author_model=author, review_model=reviewer)
        said = []
        try:
            return self.join.review_fence(j, args, self.contract if contract is None else contract, said.append), said
        except SystemExit as stop:
            return stop.code, said

    def test_a_load_bearing_join_needs_a_review_by_another_model(self):
        for author, reviewer in (("", ""), ("anthropic/opus", ""), ("", "openai/gpt"),
                                 ("anthropic/opus", " Anthropic/Opus ")):
            with self.subTest(author=author, reviewer=reviewer):
                code, said = self.fence(author, reviewer)
                self.assertEqual(self.join.EXIT_REVIEW, code)
                self.assertIn("COORD-JOIN-SAME-MODEL-REVIEW", "\n".join(said))
                self.assertIn("src/core/a.py", "\n".join(said))

    def test_two_models_pass_and_the_receipt_names_both(self):
        note, _said = self.fence("anthropic/opus", "openai/gpt")
        self.assertIn("author_model=anthropic/opus", note)
        self.assertIn("review_model=openai/gpt", note)

    def on_disk(self, steps, cont=True):
        """The fence over a real repository -> its exit code, or the note when it lets the join through."""
        with tempfile.TemporaryDirectory() as folder:
            def git(*args):
                return subprocess.run(["git", "-C", folder, "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                                      capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()
            git("init", "-q", "-b", "main")
            core = Path(folder) / "src" / "core"
            core.mkdir(parents=True)
            (core / "a.py").write_text("a\n" * 20, encoding="utf-8", newline="\n")
            git("add", "-A")
            git("commit", "-q", "-m", "base")
            git("checkout", "-q", "-b", "b")
            steps(git, core)
            j = self.join.Join(Path(folder), dict(os.environ), log=lambda _line: None)
            args = types.SimpleNamespace(branch="" if cont else "b", cont=cont, author_model="", review_model="")
            try:
                return self.join.review_fence(j, args, self.contract, lambda _line: None)
            except SystemExit as stop:
                return stop.code

    def test_a_rename_out_of_the_folder_and_a_hand_finished_join_are_held(self):
        def edit(git, core):
            (core / "a.py").write_text("b\n", encoding="utf-8", newline="\n")
            git("commit", "-qam", "edit")

        def rename(git, core):
            git("mv", "src/core/a.py", "moved.py")
            git("commit", "-q", "-m", "move")
            git("checkout", "-q", "main")

        def merged_then_more(git, core):
            edit(git, core)
            git("checkout", "-q", "main")
            git("merge", "-q", "--no-ff", "b", "-m", "join")
            git("commit", "-q", "--allow-empty", "-m", "more")

        def fast_forward(git, core):
            edit(git, core)
            git("commit", "-q", "--allow-empty", "-m", "more")
            git("checkout", "-q", "main")
            git("merge", "-q", "--ff-only", "b")
        def merged_inside_then_fast_forward(git, core):
            edit(git, core)
            git("checkout", "-q", "main")
            git("commit", "-q", "--allow-empty", "-m", "main moves")
            git("checkout", "-q", "b")
            git("merge", "-q", "--no-ff", "main", "-m", "main into b")
            git("checkout", "-q", "main")
            git("merge", "-q", "--ff-only", "b")

        def a_docs_join_after_a_held_one(git, core):
            edit(git, core)
            git("checkout", "-q", "main")
            git("checkout", "-q", "-b", "d")
            (core.parent.parent / "doc.md").write_text("x\n", encoding="utf-8", newline="\n")
            git("add", "-A")
            git("commit", "-q", "-m", "doc")
            git("checkout", "-q", "main")
            git("merge", "-q", "--no-ff", "b", "-m", "one")
            git("merge", "-q", "--no-ff", "d", "-m", "two")
        self.assertEqual(self.join.EXIT_REVIEW, self.on_disk(merged_inside_then_fast_forward))
        self.assertIn("not recorded", str(self.on_disk(a_docs_join_after_a_held_one)))
        self.assertEqual(self.join.EXIT_REVIEW, self.on_disk(rename, cont=False))
        self.assertEqual(self.join.EXIT_REVIEW, self.on_disk(merged_then_more))
        self.assertEqual(self.join.EXIT_REVIEW, self.on_disk(fast_forward))

    def test_a_folder_is_a_pattern_and_a_bad_contract_is_refused(self):
        for glob in ("src/core", "src/core/", "./src/core/**", "src\\core"):
            with self.subTest(glob=glob):
                self.assertEqual(self.join.EXIT_REVIEW, self.fence("", "", contract={"load_bearing": [glob]})[0])
        for glob in ("**/core/**", "**/src/core/a.py", "src/**/core/a.py", "/src/core/**", "**/*.py", "."):
            with self.subTest(glob=glob):
                self.assertEqual(self.join.EXIT_REVIEW, self.fence("", "", contract={"load_bearing": [glob]})[0])
        self.assertIn("not recorded", self.fence("", "", contract={"load_bearing": ["src/cor", "auth"][1:]})[0])
        for bad in ("src/core/**", [1], [""], ["src/{core,x}/**"], ["src/[c]ore"], ["src/cor"]):
            with self.subTest(bad=bad):
                self.assertEqual(self.join.EXIT_REVIEW, self.fence("a", "b", contract={"load_bearing": bad})[0])

    def test_other_paths_and_a_repo_with_no_list_are_not_held(self):
        self.assertIn("review_model=not recorded", self.fence("", "", changed=("docs/a.md",))[0])
        self.assertIn("review_model=not recorded", self.fence("", "", contract={})[0])


class WrittenRuleTests(unittest.TestCase):
    """p5, p8, p9: the rule is where the skill that needs it reads it."""

    def test_each_rule_is_present(self):
        for path, words in (
                ("pack/knowledge/no-guessing-protocol.md", "A citation is checked for support"),
                ("pack/knowledge/end-to-end-integrity.md", "sweep receipt"),
                ("pack/templates/proof-pack.template.md", "### Sweep receipt (E7)"),
                ("pack/commands/execute-with-coordination/reference/launch.md", "an empty or missing output is a void run")):
            with self.subTest(path=path):
                self.assertIn(words, (REPO / path).read_text(encoding="utf-8"))


class DreamReviewTemplate(unittest.TestCase):
    def test_the_export_button_closes_its_aria_attribute(self):
        page = (Path(__file__).resolve().parents[2] / "pack" / "templates"
                / "dream-review.template.html").read_text(encoding="utf-8")
        self.assertIn('aria-disabled="${any?"false":"true"}">Export', page)


if __name__ == "__main__":
    unittest.main()
