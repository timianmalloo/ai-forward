"""CO-S0 compile is required for large or multi-agent work only (owner's decision, 2026-12-31, revision 125).

Asked of every prose-input skill, the step was skipped by 93% of substantial turns. The rule now names what it
covers, one predicate decides it, and `audit-log.py selfcheck --gate` fails a covered turn that skipped it.
"""
import importlib.util
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "pack" / "scripts"
CASES = [
    ({"tier": "T0"}, False), ({"tier": "T1"}, False), ({}, False), ({"tier": "T1", "fan_out": 1}, False),
    ({"tier": "T1", "fan_out": None, "agent_runs": None}, False), ({"tier": "T1", "agent_runs": [{}]}, False),
    ({"tier": "T2"}, True), ({"tier": "T1", "fan_out": 2}, True), ({"tier": "T0", "agent_runs": [{}, {}]}, True),
    ({"tier": "T1", "skill": "prepare-for-coordination"}, True), ({"skill": "execute-with-coordination"}, True),
    ({"tier": "T1", "skill": "implement"}, False),
]


def load(name):
    spec = importlib.util.spec_from_file_location("scope_" + name.replace("-", "_"), SCRIPTS / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class Predicate(unittest.TestCase):
    def test_every_script_that_decides_it_agrees(self):
        """Three standalone scripts carry the predicate; a change to one alone fails here."""
        for name in ("audit-log", "dream", "session-profile"):
            module = load(name)
            for entry, want in CASES:
                self.assertIs(want, module.compile_required(entry), (name, entry))


class Gate(unittest.TestCase):
    def selfcheck(self, **entry):
        row = dict({"id": "al-1", "kind": "skill", "session": "S", "shortname": "turn", "skill": "implement",
                    "prompt": "p", "summary": "s", "done_when": "d", "compiled": False}, **entry)
        with tempfile.TemporaryDirectory() as root:
            log = pathlib.Path(root) / "audit" / "audit-log.jsonl"
            log.parent.mkdir()
            log.write_text(json.dumps(row) + "\n", encoding="utf-8")
            base = [sys.executable, str(SCRIPTS / "audit-log.py"), "--root", root, "selfcheck", "--session", "S"]
            plain = subprocess.run(base + ["--gate"], capture_output=True, text=True, encoding="utf-8", timeout=60)
            as_json = subprocess.run(base + ["--json"], capture_output=True, text=True, encoding="utf-8", timeout=60)
        return plain, json.loads(as_json.stdout)

    def test_a_large_turn_that_skipped_the_step_fails_and_is_named(self):
        plain, data = self.selfcheck(tier="T2")
        self.assertEqual(1, plain.returncode, plain.stdout)
        self.assertIn("[compile] turn", plain.stdout)
        self.assertEqual(["al-1"], [row["id"] for row in data["compile_gaps"]])

    def test_a_small_turn_a_compiled_turn_and_an_unrecorded_one_pass(self):
        for entry in ({"tier": "T1"}, {"tier": "T0"}, {"tier": "T2", "compiled": None, "compiled_from": "al-0"},
                      {"tier": "T2", "kind": "manual", "compiled": None}):
            plain, data = self.selfcheck(**entry)
            self.assertEqual((0, []), (plain.returncode, data["compile_gaps"]), (entry, plain.stdout))


class WrittenRule(unittest.TestCase):
    """Fails if a surface goes back to asking for the step everywhere, or drops one of the three triggers."""

    def test_the_standard_names_the_three_triggers(self):
        text = (ROOT / "pack/knowledge/agent-coordination.md").read_text(encoding="utf-8")
        rule = next(line for line in text.splitlines() if line.startswith("**When it runs.**") and "compile" in line.lower())
        for words in ("large or multi-agent", "tier T2", "fan-out cap of 2 or more", "either coordination skill",
                      "optional"):
            self.assertIn(words, rule)
        self.assertNotIn("before any prose-input skill grounds", text)
        self.assertNotIn("first stage of every prose-input skill", text)

    def test_no_surface_asks_for_it_everywhere(self):
        block = (ROOT / "pack/adapters/managed-blocks/AGENTS.block.md").read_text(encoding="utf-8")
        self.assertIn("large or multi-agent", " ".join(block.split()))
        for path in ("pack/commands/compile/SKILL.md", "pack/adapters/copilot/prompts/compile.prompt.md",
                     "pack/commands/create-proposal/SKILL.md"):
            text = (ROOT / path).read_text(encoding="utf-8")
            for old in ("every prose-input skill runs first", "compile the idea without adding scope, then"):
                self.assertNotIn(old, text, path)

    def test_the_two_multi_agent_skills_say_it_is_required(self):
        for name in ("prepare-for-coordination", "execute-with-coordination"):
            text = "\n".join(p.read_text(encoding="utf-8") for p in sorted((ROOT / "pack/commands" / name).rglob("*.md")))
            self.assertIn("no compiled prompt in hand: run `/compile` first", text, name)


if __name__ == "__main__":
    unittest.main()
