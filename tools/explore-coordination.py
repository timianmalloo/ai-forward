#!/usr/bin/env python3
"""explore-coordination.py - check coordination properties over EVERY order of steps, within a stated bound.

Example tests try the orders somebody thought of. This tries all of them. It drives the pack's real
functions (`check`, `fold`, `make_event`, `leader_decide`, conductor-join's `leader_fence`), not a copy:
only the storage (a list in place of the ledger files, a cell in place of the git ref) is replaced, so
that a state costs microseconds. The `leases` runs then replay sampled traces through the real ledger
files and the whole hook (`cmd_hook`), and fail on any difference; that is the link between model and code.
Who ought to hold a lease is taken from what each session was told, never from the functions under test.

A step is as fine as the code is: `claim` is three steps (check, append, settle) because the script reads the
ledger, writes it, and reads it again, with no lock between. A holder may also claim its own path again. `pin`/`reclaim`/`renew`/`release` are a read, then a
compare-and-swap.

Properties (one per run):
  write-exclusion   while a session holds a live lease on a path, the hook allows no other session there
  grant-exclusion   no two sessions are both told `granted` while their leases overlap and are live
  epoch-unique      one epoch never names two leaders, and an epoch never goes down
  join-fence        a join that carries an epoch lower than the ref's never passes the fence

Output: `cases: N` (states checked), then `holds within ...` (exit 0) or the shortest counterexample
(exit 1). A run that is cut by its state cap, or that checked nothing, exits 3: it is not a result.
"""
import argparse
import collections
import contextlib
import functools
import importlib.util
import io
import json
import random
import subprocess
import sys
import tempfile
import types
from pathlib import Path
from unittest import mock

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except (ValueError, OSError):
            pass

SCRIPTS = Path(__file__).resolve().parents[1] / "pack" / "scripts"
SESSIONS = ("a", "b", "c")
CLAIMS = ("src/**", "src/x.py")      # two patterns that overlap
TARGET = "src/x.py"                  # the file every session wants to write
TTL = 2                              # ticks
STATE_CAP = 3_000_000


def load(name):
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))
    spec = importlib.util.spec_from_file_location("explored_" + name.replace("-", "_"), str(SCRIPTS / (name + ".py")))
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def ordered(events):
    """read_events' own order; the on-disk replay fails if this ever differs from it."""
    return sorted(events, key=lambda e: (e.get("at", 0.0), e.get("session", ""), e.get("seq", 0)))


# ------------------------------------------------------------------ leases

Lease = collections.namedtuple("Lease", "now events pending granted")
# events: ((kind, session, path, at), ...) in append order; pending: ((session, path, at, appended), ...)
# claims under way that were not answered; granted: ((session, path, at), ...) claims answered `granted`.


class Leases:
    def __init__(self, core):
        self.core = core
        self.rows = []
        core.read_events = lambda _root: (ordered(self.rows), [], 1)
        core.append_event = lambda _root, event: self.rows.append(dict(event, seq=1 + sum(
            row["session"] == event["session"] for row in self.rows)))

    def start(self):
        return Lease(0, (), (), ())

    def materialise(self, state):
        seq, rows = collections.Counter(), []
        for kind, session, path, at in state.events:
            seq[session] += 1
            rows.append(self.core.make_event(kind, session, session, "WI-" + session, path, at, TTL, seq[session]))
        return rows

    def decide(self, state, session, path):
        self.rows = self.materialise(state)
        return self.core.check("memory", path, session, state.now)["decision"]

    def live(self, state):
        return list(self.core.fold(ordered(self.materialise(state)), state.now).values())

    def steps(self, state):
        yield "clock +1", state._replace(now=state.now + 1)
        waiting = {claim[0] for claim in state.pending}
        holding = {(lease["session"], lease["path"]) for lease in self.live(state)}
        for session in SESSIONS:
            if session in waiting:
                continue
            for path in CLAIMS:
                if (session, path) in holding:
                    yield "{} releases {}".format(session, path), state._replace(
                        events=state.events + (("release", session, path, state.now),),
                        granted=tuple(g for g in state.granted if g[:2] != (session, path)))
                if self.decide(state, session, path) == "allow":
                    yield "{} claims {}: check passes".format(session, path), state._replace(
                        pending=tuple(sorted(state.pending + ((session, path, state.now, False),))))
        for item in state.pending:
            session, path, at, appended = item
            rest = tuple(p for p in state.pending if p != item)
            if not appended:
                yield "{} claims {}: appended".format(session, path), state._replace(
                    events=state.events + (("claim", session, path, at),),
                    pending=tuple(sorted(rest + ((session, path, at, True),))))
                continue
            answer, written = self.settle(state, session, path, at)
            # Any answer but `granted` takes back what the session was told before about this path.
            kept = tuple(g for g in state.granted if g[:2] != (session, path))
            yield "{} claims {}: settled, told `{}`".format(
                session, path, "granted" if answer == "allow" else "withdrawn"), state._replace(
                    events=state.events + written, pending=rest,
                    granted=tuple(sorted(kept + ((session, path, at),))) if answer == "allow" else kept)

    def settle(self, state, session, path, at):
        """The real settle_claim over this state -> (its answer, the rows it appended)."""
        self.rows = self.materialise(state)
        before = len(self.rows)
        answer = self.core.settle_claim("memory", self.core.make_event(
            "claim", session, session, "WI-" + session, path, at, TTL))["decision"]
        return answer, tuple((row["kind"], row["session"], row["path"], int(row["at"])) for row in self.rows[before:])

    def write_exclusion(self, state):
        # Who holds a lease comes from what each session was TOLD, never from fold or lease_covers: those are
        # under test. Every pattern in CLAIMS covers TARGET, by construction.
        holders = {session for session, _path, at in state.granted if at + TTL > state.now}
        for session in SESSIONS:
            if holders - {session} and self.decide(state, session, TARGET) != "deny":
                return "{} may write {} while {} holds it".format(session, TARGET, sorted(holders - {session}))
        return None

    def grant_exclusion(self, state):
        now = [g for g in state.granted if g[2] + TTL > state.now]
        for index, one in enumerate(now):
            for two in now[index + 1:]:
                if one[0] != two[0]:              # every pair of patterns in CLAIMS overlaps
                    return "{} and {} were both told `granted` for overlapping paths ({}, {})".format(
                        one[0], two[0], one[1], two[1])
        return None

    def replay(self, states, real):
        """The same traces through the real files, and a write through the whole hook: each must agree."""
        compared = 0
        # The hook lists every parent folder of a path to spell it as the disk does; a full temp folder made that
        # most of the run. The checkout does not change during a replay, so each path is spelled once.
        real._physical_spelling = functools.lru_cache(maxsize=None)(real._physical_spelling)
        with tempfile.TemporaryDirectory() as checkout:
            subprocess.run(["git", "init", "-q", checkout], check=True, capture_output=True, timeout=60)
            (Path(checkout) / "src").mkdir()
            return self.replay_in(Path(checkout).resolve(), states, real, compared)

    def replay_in(self, checkout, states, real, compared):
        write = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Write",
                            "tool_input": {"file_path": str(checkout / TARGET)}})
        for state in states:
            with tempfile.TemporaryDirectory() as folder:
                for row in self.materialise(state):
                    row.pop("seq")                      # the real writer numbers its own rows
                    real.append_event(folder, row)
                for session in SESSIONS:
                    for path in CLAIMS:
                        compared += 1
                        disk = real.check(folder, path, session, state.now)["decision"]
                        if disk == "not_checked" and not state.events:
                            continue                    # no ledger yet: the real check says so
                        memory = self.decide(state, session, path)
                        if disk != memory:
                            return compared, "model and code differ for {} on {}: {} against {}".format(
                                session, path, memory, disk)
                    compared += 1
                    answer = real.cmd_hook(folder, session, session, state.now, write, repo=str(checkout),
                                           host="claude", cwd=str(checkout))
                    hook = real.hook_decision_of(json.loads(answer))
                    if hook != self.decide(state, session, TARGET):
                        return compared, "the hook and check differ for {}: {}".format(session, hook)
                for session, path, at, appended in state.pending:
                    if appended:                        # last: this one writes to the ledger
                        compared += 1
                        event = real.make_event("claim", session, session, "WI-" + session, path, at, TTL)
                        before = len(real.read_events(folder)[0])
                        disk = real.settle_claim(folder, event)["decision"]
                        grown = len(real.read_events(folder)[0]) - before
                        memory, written = self.settle(state, session, path, at)
                        if (disk, grown) != (memory, len(written)):
                            return compared, "settling differs for {} on {}: {} against {}".format(
                                session, path, memory, disk)
                        break
        return compared, None


# ------------------------------------------------------------------ leader

Lead = collections.namedtuple("Lead", "now version record reads named joins")
# record: the ref's content as sorted items or None; reads: ((session, action, version, now), ...) not yet
# written; named: ((epoch, leader), ...) ever installed; joins: the epoch each session's plan carries.


class Leader:
    def __init__(self, core, join):
        self.core, self.join = core, join
        core.LEADER_QUIET = 1

    def start(self):
        return Lead(0, 0, None, (), (), ())

    def steps(self, state):
        yield "clock +1", state._replace(now=state.now + 1)
        record = dict(state.record) if state.record else None
        busy = {read[0] for read in state.reads}
        carried = dict(state.joins)
        for session in SESSIONS[:2]:
            if session not in busy:
                for action in ("pin", "reclaim", "renew", "release"):
                    new, _refusal = self.core.leader_decide(action, record, state.now, session, session, TTL)
                    if new is not None:
                        yield "{} {}: reads the ref".format(session, action), state._replace(
                            reads=tuple(sorted(state.reads + ((session, action, state.version, _items(new)),))))
            if record and carried.get(session) != record["epoch"]:
                carried_now = dict(carried, **{session: record["epoch"]})
                yield "{} plans a join under epoch {}".format(session, record["epoch"]), state._replace(
                    joins=tuple(sorted(carried_now.items())))
        for read in state.reads:
            session, action, version, new = read
            rest = tuple(r for r in state.reads if r != read)
            if version != state.version:
                yield "{} {}: compare-and-swap refused".format(session, action), state._replace(reads=rest)
                continue
            written = dict(new)
            named = state.named
            if written["leader"]:
                named = tuple(sorted(set(named) | {(written["epoch"], written["leader"])}))
            yield "{} {}: written".format(session, action), state._replace(
                reads=rest, version=state.version + 1, record=new, named=named)

    def epoch_unique(self, state):
        epochs = [epoch for epoch, _leader in state.named]
        if len(epochs) != len(set(epochs)):
            return "one epoch named two leaders: {}".format(state.named)
        if state.record and epochs and dict(state.record)["epoch"] < max(epochs):
            return "the epoch went down to {} after {}".format(dict(state.record)["epoch"], max(epochs))
        return None

    def join_fence(self, state):
        if not state.record:
            return None
        record = dict(state.record)
        for session, carried in state.joins:
            if self.passes(record, state.now, carried) and carried < record["epoch"]:
                return "{}'s join carries epoch {} and passed the fence at epoch {}".format(
                    session, carried, record["epoch"])
        return None

    def passes(self, record, now, carried):
        payload = json.dumps({"state": self.core.leader_state(record, now), "epoch": record["epoch"],
                              "leader": record["leader"]})
        done = types.SimpleNamespace(returncode=0, stdout=payload, stderr="")
        with mock.patch.object(self.join.subprocess, "run", return_value=done):
            try:
                self.join.leader_fence(types.SimpleNamespace(root=".", env={}), carried, lambda _line: None)
            except SystemExit:
                return False
        return True


def _items(record):
    return tuple(sorted(record.items()))


# ------------------------------------------------------------------ search

def explore(model, broken, depth):
    """Breadth first, so the first counterexample is a shortest one. -> (parents, trace or None, message)."""
    first = model.start()
    parents, frontier = {first: None}, [first]
    for _level in range(depth + 1):
        following = []
        for state in frontier:
            message = broken(state)
            if message:
                trace = []
                while parents[state]:
                    state, step = parents[state]
                    trace.append(step)
                return parents, trace[::-1], message
            if _level == depth:
                continue
            for step, new in model.steps(state):
                if new not in parents:
                    parents[new] = (state, step)
                    following.append(new)
                    if len(parents) > STATE_CAP:
                        raise OverflowError("more than {} states".format(STATE_CAP))
        frontier = following
    return parents, None, None


PROPERTIES = {"write-exclusion": (Leases, "write_exclusion", 10), "grant-exclusion": (Leases, "grant_exclusion", 10),
              "epoch-unique": (Leader, "epoch_unique", 12), "join-fence": (Leader, "join_fence", 12)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("property", choices=sorted(PROPERTIES))
    parser.add_argument("--depth", type=int, help="steps in the longest order (default: the claim's own bound)")
    parser.add_argument("--replay", type=int, default=60, help="traces replayed through the real ledger files")
    args = parser.parse_args(argv)
    kind, name, depth = PROPERTIES[args.property]
    depth = args.depth or depth
    core = load("coord-core")
    model = kind(core) if kind is Leases else kind(core, load("conductor-join"))
    try:
        states, trace, message = explore(model, getattr(model, name), depth)
    except OverflowError as exc:
        print("cases: 0\nNOT A RESULT: {}".format(exc))
        return 3
    print("cases: {}".format(len(states)))
    if len(states) < 2:
        print("NOT A RESULT: nothing was explored")
        return 3
    if kind is Leases and not message and not any(state.granted for state in states):
        print("NOT A RESULT: no session was ever told `granted`, so nothing could be violated")
        return 3
    if kind is Leases and args.replay:
        pool = sorted((s for s in states if s.events), key=repr)
        picked = random.Random(20261230).sample(pool, min(args.replay, len(pool)))
        with contextlib.redirect_stdout(io.StringIO()):
            compared, difference = model.replay(picked, load("coord-core"))
        print("replayed: {} traces, {} decisions through the real ledger files".format(len(picked), compared))
        if difference or not compared:
            print("NOT LINKED TO THE CODE: {}".format(difference or "nothing was compared"))
            return 1
    if message:
        print("COUNTEREXAMPLE in {} steps: {}".format(len(trace), message))
        for number, step in enumerate(trace, 1):
            print("  {}. {}".format(number, step))
        return 1
    bound = ("{} sessions, 2 overlapping patterns, lease of {} ticks".format(len(SESSIONS), TTL) if kind is Leases
             else "2 sessions, designation of {} ticks, quiet period of 1".format(TTL))
    print("holds within: {}, every order of up to {} steps".format(bound, depth))
    return 0


if __name__ == "__main__":
    sys.exit(main())
