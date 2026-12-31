"""prove.py and explore-coordination.py: a false claim is not proven, and a broken rule yields a counterexample.

CI re-reads the recorded runs (`prove.py gate`); it does not re-run every oracle twice. These tests keep the
two tools themselves honest on every platform.
"""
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


def load(relative, name):
    spec = importlib.util.spec_from_file_location(name, str(REPO / relative))
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def run(function, *args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = function(*args)
    return code, out.getvalue()


class ProveTests(unittest.TestCase):
    def setUp(self):
        self.m = load("pack/scripts/prove.py", "prove_under_test")

    def test_the_false_claims_are_refused(self):
        self.assertEqual(0, *run(self.m.cmd_self_test, None))

    def test_the_committed_register_is_within_its_limits(self):
        with mock.patch.object(self.m, "repo_root", return_value=REPO):
            code, text = run(self.m.cmd_gate, None)
        self.assertEqual(0, code, text)

    def test_the_gate_fails_on_a_new_gap_and_on_a_script_with_no_claim(self):
        claims, runs, limits = self.m.read_register(REPO)
        table = self.m.survey(REPO, claims, runs)
        bare, _total = self.m.unclaimed(REPO, claims)
        self.assertEqual([], self.m.over_limit(claims, table, bare, limits))
        worse = dict(table, **{"copilot-deny-top-level": ("refuted", "planted")})
        self.assertIn("copilot-deny-top-level is refuted", self.m.over_limit(claims, worse, bare, limits)[0])
        self.assertIn("have no claim", self.m.over_limit(claims, table, bare + ["pack/scripts/new.py"], limits)[0])
        self.assertTrue(self.m.over_limit(claims, table, bare, None), "a register with no limits is not a pass")

    def test_an_empty_or_torn_register_is_not_clean(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / self.m.REGISTER
            path.parent.mkdir(parents=True)
            for text in ("", "\n", "{\"kind\": \"claim\"", "{\"kind\": \"claim\", \"id\": \"x\"}\n"):
                path.write_text(text, encoding="utf-8")
                with self.subTest(text=text), self.assertRaises(self.m.Bad):
                    self.m.read_register(folder)

    def test_skipped_tests_are_not_cases(self):
        self.assertEqual(0, self.m.cases_in("Ran 2 tests in 0.1s\n\nOK (skipped=2)"))
        self.assertEqual(3, self.m.cases_in("Ran 3 tests in 0.1s\n\nOK"))
        self.assertEqual(0, self.m.cases_in("all good"))

    def test_an_inconclusive_receipt_is_no_evidence_and_a_failed_one_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            receipts = Path(folder) / "docs/proof/harness-evals"
            receipts.mkdir(parents=True)
            evals = load("pack/scripts/harness-eval.py", "prove_receipt_eval")
            here = mock.patch.object(self.m.Path, "cwd", return_value=Path(folder))
            for verdict, digest, want in (("pass", evals.pack_digest(Path(folder)), 0), ("pass", "other", 1),
                                          ("fail", evals.pack_digest(Path(folder)), 1),
                                          ("inconclusive", evals.pack_digest(Path(folder)), 3)):
                (receipts / "agy.json").write_text(json.dumps({
                    "version": "1", "pack_sha256": digest, "evals": {"HE-04": {"verdict": verdict}}}), encoding="utf-8")
                args = type("Args", (), {"host": "agy", "eval": "HE-04"})
                with self.subTest(verdict=verdict, digest=digest[:5]), here:
                    self.assertEqual(want, run(self.m.cmd_receipt, args)[0])


class ExplorerTests(unittest.TestCase):
    """Small depths here; the register's claims run the full bounds."""

    def setUp(self):
        self.x = load("tools/explore-coordination.py", "explore_under_test")

    def explore(self, prop, depth, change=None):
        kind, name, _depth = self.x.PROPERTIES[prop]
        core = self.x.load("coord-core")
        join = self.x.load("conductor-join")
        if change:
            change(core, join)
        model = kind(core) if kind is self.x.Leases else kind(core, join)
        return self.x.explore(model, getattr(model, name), depth), model

    def test_the_rules_hold(self):
        for prop, depth in (("write-exclusion", 6), ("grant-exclusion", 6), ("epoch-unique", 8), ("join-fence", 8)):
            with self.subTest(prop=prop):
                (states, trace, message), _model = self.explore(prop, depth)
                self.assertIsNone(message, trace)
                self.assertGreater(len(states), 100)

    def test_a_claim_that_does_not_read_again_yields_the_double_grant(self):
        def trusting(core, _join):
            core.settle_claim = lambda _root, _event: {"decision": "allow"}
        (_states, trace, message), _model = self.explore("grant-exclusion", 6, trusting)
        self.assertIn("both told `granted`", message or "")
        self.assertEqual(6, len(trace), trace)

    def test_the_replay_notices_a_settle_step_that_differs(self):
        (states, _trace, _message), model = self.explore("grant-exclusion", 5)
        picked = sorted((s for s in states if any(claim[3] for claim in s.pending)), key=repr)[:20]
        real = self.x.load("coord-core")
        real.settle_claim = lambda _root, _event: {"decision": "deny"}
        self.assertIn("settling differs", model.replay(picked, real)[1] or "")

    def test_a_check_that_always_allows_yields_a_counterexample(self):
        kind, name, _depth = self.x.PROPERTIES["write-exclusion"]
        core = self.x.load("coord-core")
        model = kind(core)
        check = core.check
        core.check = lambda *args, **kwargs: dict(check(*args, **kwargs), decision="allow")
        _states, trace, message = self.x.explore(model, getattr(model, name), 4)
        self.assertIn("may write", message)
        self.assertEqual(3, len(trace), trace)

    def test_a_broken_rule_inside_the_lease_code_is_noticed(self):
        """The first version asked `fold` and `lease_covers` who held a lease, so breaking them hid itself."""
        for name, broken in (("fold", lambda _events, _now: {}), ("overlaps", lambda _a, _b: False),
                             ("lease_covers", lambda _lease, _path: False)):
            with self.subTest(broken=name):
                (_states, _trace, message), _model = self.explore(
                    "write-exclusion", 5, lambda core, _join, name=name, broken=broken: setattr(core, name, broken))
                self.assertIn("may write", message or "")

    def test_a_hook_that_disagrees_with_check_is_caught(self):
        (states, _trace, _message), model = self.explore("write-exclusion", 4)
        picked = sorted((s for s in states if s.events), key=repr)[:40]
        real = self.x.load("coord-core")
        real._native_lease_covers = lambda *_args: False
        self.assertIn("the hook and check differ", model.replay(picked, real)[1] or "")

    def test_removing_the_epoch_check_yields_a_counterexample(self):
        def open_fence(_core, join):
            join.leader_fence = lambda *_args: None
        (_states, trace, message), _model = self.explore("join-fence", 9, open_fence)
        self.assertIn("passed the fence", message or "")
        self.assertTrue(trace)

    def test_a_model_that_differs_from_the_code_is_caught(self):
        (states, _trace, _message), model = self.explore("write-exclusion", 4)
        picked = sorted((s for s in states if s.events), key=repr)[:20]
        real = self.x.load("coord-core")
        self.assertIsNone(model.replay(picked, real)[1])
        honest = model.decide
        model.decide = lambda state, session, path: "allow" if session == "b" else honest(state, session, path)
        self.assertIn("model and code differ", model.replay(picked, real)[1])

    def test_a_run_in_which_nobody_holds_a_lease_is_not_a_result(self):
        load_real = self.x.load

        def refuse_all(name):
            module = load_real(name)
            if name == "coord-core":
                module.check = lambda *_args, **_kwargs: {"decision": "deny"}
            return module
        with mock.patch.object(self.x, "load", refuse_all):
            code, text = run(self.x.main, ["write-exclusion", "--depth", "4", "--replay", "0"])
        self.assertEqual(3, code)
        self.assertIn("no session was ever told", text)

    def test_a_run_cut_by_the_state_cap_is_not_a_result(self):
        with mock.patch.object(self.x, "STATE_CAP", 50):
            code, text = run(self.x.main, ["write-exclusion", "--depth", "4"])
        self.assertEqual(3, code)
        self.assertIn("NOT A RESULT", text)


if __name__ == "__main__":
    unittest.main()
