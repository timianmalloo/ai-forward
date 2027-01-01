import ast
import concurrent.futures
import hashlib
import importlib.util
import io
import json
import os
import random
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock


REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "pack" / "scripts" / "docs-graph.py"
TRAVERSAL_FIXTURE = REPO / "tests" / "docs_explorer" / "traversal-policy-v1.json"
TRAVERSAL_RUNNER = REPO / "tests" / "docs_explorer" / "traversal_parity_runner.js"


def load_module():
    spec = importlib.util.spec_from_file_location("docs_graph", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(module)
    return module


class DocsGraphTests(unittest.TestCase):
    def test_rollup_writes_utf8_when_console_encoding_cannot_encode_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            (root / "design.md").write_text(
                """---
id: design-unicode
title: Unicode design
type: design
status: accepted
owner: "@maintainers"
tags: [test]
links: []
review-by: 2099-01-01
summary: Exercises Unicode rollup output.
---

# Unicode design

## Adversarial analysis (STRIDE-lite)

| Boundary | STRIDE | Disposition | Control | Negative test |
|---|---|---|---|---|
| source → sink | **T** | mitigate | validate | rejects invalid input |
""",
                encoding="utf-8",
            )
            environment = {**os.environ, "PYTHONIOENCODING": "cp1252"}

            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--root",
                    str(root),
                    "rollup",
                    "--heading",
                    "Adversarial analysis (STRIDE-lite)",
                    "--type",
                    "design",
                ],
                capture_output=True,
                env=environment,
                check=False,
            )

            self.assertEqual(0, result.returncode, result.stderr.decode("utf-8"))
            self.assertIn("source → sink", result.stdout.decode("utf-8"))

    def test_traversal_policies_match_javascript_for_shared_fixture(self):
        module = load_module()
        fixture = json.loads(TRAVERSAL_FIXTURE.read_text(encoding="utf-8"))
        by_id = {artifact["id"]: artifact for artifact in fixture["artifacts"]}

        for policy, rules in fixture["policies"].items():
            with self.subTest(policy=policy):
                original = module.POLICIES.get(policy)
                module.POLICIES[policy] = rules
                try:
                    for hops in range(3):
                        python_paths = module.traverse_context(
                            by_id, fixture["rootId"], policy, hops
                        )[3]
                        javascript_paths = self._javascript_paths(
                            fixture["artifacts"], fixture["rootId"], rules, hops
                        )
                        self.assertEqual(python_paths, javascript_paths)
                finally:
                    if original is None:
                        module.POLICIES.pop(policy, None)
                    else:
                        module.POLICIES[policy] = original

    def test_seeded_traversal_property_cases_match_javascript(self):
        module = load_module()
        randomizer = random.Random(0xA1F0)
        relations = ["implements", "depends-on", "tested-by", "documents"]
        directions = ["outbound", "inbound"]

        for case_number in range(16):
            node_count = randomizer.randint(2, 18)
            ids = [f"node-{ordinal:02d}" for ordinal in range(node_count)]
            artifacts = [
                {
                    "id": artifact_id,
                    "title": artifact_id,
                    "type": "doc",
                    "status": "accepted",
                    "links": [],
                }
                for artifact_id in ids
            ]
            seen = set()
            for _ in range(randomizer.randint(node_count, node_count * 4)):
                source = randomizer.choice(artifacts)
                target = randomizer.choice(ids + ["missing"])
                relation = randomizer.choice(relations)
                key = (source["id"], relation, target)
                if key in seen:
                    continue
                seen.add(key)
                source["links"].append({"to": target, "rel": relation})
            randomizer.shuffle(artifacts)
            for artifact in artifacts:
                randomizer.shuffle(artifact["links"])
            rules = [
                {"rel": relation, "direction": direction, "priority": priority}
                for priority, relation in enumerate(randomizer.sample(relations, len(relations)))
                for direction in randomizer.sample(directions, len(directions))
            ]
            root_id = randomizer.choice(ids)
            by_id = {artifact["id"]: artifact for artifact in artifacts}
            module.POLICIES["property-test"] = rules

            for hops in range(3):
                with self.subTest(case=case_number, hops=hops):
                    python_paths = module.traverse_context(
                        by_id, root_id, "property-test", hops
                    )[3]
                    javascript_paths = self._javascript_paths(
                        artifacts, root_id, rules, hops
                    )
                    self.assertEqual(python_paths, javascript_paths)
                    self.assertEqual(
                        len({path["to"] for path in python_paths}),
                        len(python_paths),
                    )

        module.POLICIES.pop("property-test", None)

    @staticmethod
    def _javascript_paths(artifacts, root_id, rules, hops):
        completed = subprocess.run(
            ["node", str(TRAVERSAL_RUNNER)],
            input=json.dumps(
                {
                    "artifacts": artifacts,
                    "rootId": root_id,
                    "rules": rules,
                    "hops": hops,
                }
            ),
            text=True,
            capture_output=True,
            check=True,
        )
        return json.loads(completed.stdout)

    def test_extract_mermaid_blocks_does_not_bleed_titles(self):
        module = load_module()
        text = """# Document

## First flow

```mermaid
flowchart LR
  A --> B
```

Some prose.

## Second flow
```mermaid
sequenceDiagram
  A->>B: Hi
```
"""

        diagrams = module.extract_mermaid_blocks(text)

        self.assertEqual(
            [
                ("First flow", "flowchart LR\n  A --> B"),
                ("Second flow", "sequenceDiagram\n  A->>B: Hi"),
            ],
            diagrams,
        )

    def test_context_packet_is_deterministic_and_bounded(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            self._write_artifact(
                root / "root.md",
                artifact_id="root",
                title="Root",
                links=[{"to": "child", "rel": "depends-on"}],
                body="## Contract\n\nRetry contract is authoritative.\n",
            )
            self._write_artifact(
                root / "child.md",
                artifact_id="child",
                title="Child",
                links=[{"to": "root", "rel": "tested-by"}],
                body="## Proof\n\nThe retry boundary is tested.\n",
            )

            first = self._run_context(root, "root", max_bytes=8192)
            second = self._run_context(root, "root", max_bytes=8192)

            self.assertEqual(first, second)
            self.assertEqual("grounding-packet/v1", first["schemaVersion"])
            self.assertEqual("root", first["rootId"])
            self.assertLessEqual(first["budget"]["bytesUsed"], 8192)
            self.assertEqual(
                ["root", "child"],
                list(dict.fromkeys(chunk["artifactId"] for chunk in first["chunks"])),
            )
            self.assertEqual(64, len(first["graphSha256"]))
            self.assertTrue(all(len(chunk["sha256"]) == 64 for chunk in first["chunks"]))

    def test_context_hash_and_paths_are_stable_for_relative_and_absolute_roots(self):
        # Outside the repository: a temp dir inside REPO raced the mirror test's copytree of the
        # whole repo under xdist (it vanished mid-copy). The relative root is taken from its own cwd.
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            self._write_artifact(
                root / "root.md",
                artifact_id="root",
                title="Root",
                links=[],
                body="## Contract\n\nStable checkout identity.\n",
            )
            relative_root = root.relative_to(temp)

            relative = self._run_context(relative_root, "root", max_bytes=8192, cwd=temp)
            absolute = self._run_context(root.resolve(), "root", max_bytes=8192)

            self.assertEqual(relative["graphSha256"], absolute["graphSha256"])
            self.assertEqual(
                [chunk["path"] for chunk in relative["chunks"]],
                [chunk["path"] for chunk in absolute["chunks"]],
            )
            self.assertEqual("docs/root.md", relative["chunks"][0]["path"])

    def test_derive_and_context_use_the_same_graph_snapshot_hash(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            self._write_artifact(
                root / "root.md",
                artifact_id="root",
                title="Root",
                links=[],
                body="## Contract\n\nOne canonical graph identity.\n",
            )
            derive = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--root",
                    str(root),
                    "derive",
                    "--project",
                    "Stable Project",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(0, derive.returncode, derive.stderr)
            index_text = (root / "docs-index.js").read_text(encoding="utf-8")
            index = json.loads(index_text.split("window.DOCS_INDEX = ", 1)[1].rsplit(";", 1)[0])

            packet = self._run_context(root, "root", max_bytes=8192)

            self.assertEqual("Stable Project", packet["coverage"]["roots"][0])
            self.assertEqual(index["graphSha256"], packet["graphSha256"])

    def test_derive_discovers_safe_html_surfaces_without_changing_graph_hash(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            (root / "audit").mkdir(parents=True)
            (root / "design").mkdir()
            (root / "_site").mkdir()
            (root / "ai-forward-pack" / "templates").mkdir(parents=True)
            self._write_artifact(
                root / "audit" / "audit-log.md",
                artifact_id="audit-log",
                title="Audit Log",
                links=[],
                body="## Audit\n\nDurable history.\n",
            )
            (root / "index.html").write_text(
                "<html><head><title>Portal</title></head></html>",
                encoding="utf-8",
            )
            (root / "audit" / "index.html").write_text(
                "<html><head><title>Audit &amp; Change Log</title></head></html>",
                encoding="utf-8",
            )
            (root / "design" / "theme-preview.html").write_text(
                "<html><body>Preview</body></html>",
                encoding="utf-8",
            )
            (root / "_site" / "index.html").write_text(
                "<html><head><title>Documentation Bundle</title></head></html>",
                encoding="utf-8",
            )
            (root / "ai-forward-pack" / "templates" / "hidden.html").write_text(
                "<html><head><title>Template</title></head></html>",
                encoding="utf-8",
            )

            module = load_module()
            module.cmd_derive(
                SimpleNamespace(
                    root=str(root),
                    project="Portal",
                    generator="test",
                    out=None,
                )
            )
            first = json.loads(
                (root / "docs-index.js")
                .read_text(encoding="utf-8")
                .split("window.DOCS_INDEX = ", 1)[1]
                .rsplit(";", 1)[0]
            )
            first_hash = first["graphSha256"]
            (root / "audit" / "index.html").write_text(
                "<html><head><title>Renamed audit surface</title></head></html>",
                encoding="utf-8",
            )
            module.cmd_derive(
                SimpleNamespace(
                    root=str(root),
                    project="Portal",
                    generator="test",
                    out=None,
                )
            )
            second = json.loads(
                (root / "docs-index.js")
                .read_text(encoding="utf-8")
                .split("window.DOCS_INDEX = ", 1)[1]
                .rsplit(";", 1)[0]
            )

            self.assertEqual(first_hash, second["graphSha256"])
            self.assertEqual(module.SURFACE_LIMIT, first["limits"]["surfaces"])
            self.assertEqual(
                [
                    "docs/audit/index.html",
                    "docs/_site/index.html",
                    "docs/design/theme-preview.html",
                ],
                [surface["path"] for surface in first["surfaces"]],
            )
            self.assertEqual(
                ["audit", "documentation", "design-preview"],
                [surface["kind"] for surface in first["surfaces"]],
            )
            self.assertEqual("Audit & Change Log", first["surfaces"][0]["title"])
            self.assertEqual("audit-log", first["surfaces"][0]["artifactId"])
            self.assertEqual("Theme Preview", first["surfaces"][2]["title"])
            self.assertNotIn("docs/index.html", [surface["path"] for surface in first["surfaces"]])
            self.assertFalse(
                any("templates" in surface["path"] for surface in first["surfaces"])
            )

    def test_html_surface_discovery_preserves_script_shaped_titles_as_data(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            (root / "tool.html").write_text(
                "<title><script>window.__surfaceOwned = true</script></title>",
                encoding="utf-8",
            )

            surfaces = module.discover_html_surfaces(str(root), [], [])

        self.assertEqual(
            "window.__surfaceOwned = true",
            surfaces[0]["title"],
        )

    def test_html_surface_discovery_uses_first_non_empty_title(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            (root / "tool.html").write_text(
                "<title>   </title><title>First title</title><title>Second title</title>",
                encoding="utf-8",
            )

            module = load_module()
            surfaces = module.discover_html_surfaces(str(root), [], [])

        self.assertEqual("First title", surfaces[0]["title"])

    def test_html_surface_discovery_fails_closed_above_surface_limit(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            for index in range(module.SURFACE_LIMIT + 1):
                (root / f"tool-{index:03d}.html").write_text(
                    f"<title>Tool {index}</title>",
                    encoding="utf-8",
                )

            with self.assertRaises(module.DocsGraphError) as captured:
                module.discover_html_surfaces(str(root), [], [])

        self.assertEqual("SURFACE_LIMIT_EXCEEDED", captured.exception.code)
        self.assertEqual(4, captured.exception.exit_code)

    def test_html_surface_discovery_rejects_non_regular_files_without_reading_them(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            path = root / "linked.html"
            path.write_text("not read", encoding="utf-8")
            fake_stat = SimpleNamespace(
                st_mode=module.stat.S_IFLNK,
                st_file_attributes=0,
            )
            with mock.patch.object(module.os, "lstat", return_value=fake_stat), mock.patch(
                "builtins.open", side_effect=AssertionError("symlink should not be opened")
            ):
                surfaces = module.discover_html_surfaces(str(root), [], [])

        self.assertEqual([], surfaces)

    def test_context_include_changes_matches_public_paths_for_absolute_root(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            (root / "audit").mkdir(parents=True)
            self._write_artifact(root / "root.md", "root", "Root", [], "## Root\n\nBody.\n")
            (root / "audit" / "change-log.jsonl").write_text(
                json.dumps(
                    {
                        "id": "cl-0001",
                        "datetime": "2026-07-10T00:00:00Z",
                        "summary": "Changed root.",
                        "artifacts": ["docs/root.md"],
                    }
                )
                + "\n",
                encoding="utf-8",
            )

            result = self._run_raw(root.resolve(), "--id", "root", "--include-changes")

            self.assertEqual(0, result.returncode, result.stderr.decode("utf-8"))
            packet = json.loads(result.stdout.decode("utf-8"))
            self.assertEqual(["cl-0001"], [change["id"] for change in packet["changes"]])

    def test_context_include_changes_excludes_superseded_entries(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            (root / "audit").mkdir(parents=True)
            self._write_artifact(root / "root.md", "root", "Root", [], "## Root\n\nBody.\n")
            entries = [
                {
                    "id": "cl-0001",
                    "datetime": "2026-07-09T00:00:00Z",
                    "summary": "Old decision.",
                    "artifacts": ["docs/root.md"],
                },
                {
                    "id": "cl-0002",
                    "datetime": "2026-07-10T00:00:00Z",
                    "summary": "Replacement decision.",
                    "artifacts": ["docs/root.md"],
                    "supersedes": "cl-0001",
                },
            ]
            (root / "audit" / "change-log.jsonl").write_text(
                "".join(json.dumps(entry) + "\n" for entry in entries),
                encoding="utf-8",
            )

            packet = json.loads(
                self._run_raw(root, "--id", "root", "--include-changes").stdout.decode("utf-8")
            )

            self.assertEqual(["cl-0002"], [change["id"] for change in packet["changes"]])

    def test_context_error_uses_stderr_only_and_stable_exit(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--root",
                    str(root),
                    "context",
                    "--id",
                    "missing",
                    "--policy",
                    "grounding",
                    "--hops",
                    "1",
                    "--max-bytes",
                    "4096",
                ],
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(2, result.returncode)
            self.assertEqual("", result.stdout)
            error = json.loads(result.stderr)
            self.assertEqual("docs-graph-error/v1", error["schemaVersion"])
            self.assertEqual("ROOT_NOT_FOUND", error["error"]["code"])

    def test_context_rejects_duplicate_typed_links(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            links = [
                {"to": "child", "rel": "depends-on"},
                {"to": "child", "rel": "depends-on"},
            ]
            self._write_artifact(root / "root.md", "root", "Root", links, "# Root\n")
            self._write_artifact(root / "child.md", "child", "Child", [], "# Child\n")

            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--root",
                    str(root),
                    "context",
                    "--id",
                    "root",
                    "--policy",
                    "grounding",
                    "--hops",
                    "1",
                ],
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(3, result.returncode)
            self.assertEqual("", result.stdout)
            self.assertEqual("GRAPH_INVALID", json.loads(result.stderr)["error"]["code"])

    def test_analyze_reports_missing_id_without_crashing(self):
        module = load_module()
        problems = []

        by_id, inbound, stale, flagged, orphans = module.analyze(
            [{"_path": "docs/invalid.md", "links": [], "status": "draft"}],
            problems,
        )

        self.assertEqual({}, by_id)
        self.assertEqual({}, inbound)
        self.assertEqual([], stale)
        self.assertEqual([], flagged)
        self.assertEqual([], orphans)

    def test_derive_excludes_artifacts_missing_required_identity(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            (root / "invalid.md").write_text(
                "---\ntitle: Missing identity\ntype: doc\nstatus: draft\nlinks: []\n---\nBody\n",
                encoding="utf-8",
            )

            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--root",
                    str(root),
                    "derive",
                    "--project",
                    "Malformed fixture",
                ],
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(0, result.returncode, result.stderr)
            index_text = (root / "docs-index.js").read_text(encoding="utf-8")
            index = json.loads(
                index_text.split("window.DOCS_INDEX = ", 1)[1].rsplit(";", 1)[0]
            )
            self.assertEqual([], index["artifacts"])

    def test_derive_fails_closed_above_relationship_limit(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            module = load_module()
            links = [
                {"to": f"target-{index}", "rel": "depends-on"}
                for index in range(module.RELATIONSHIP_LIMIT + 1)
            ]
            self._write_artifact(root / "root.md", "root", "Root", links, "Body\n")

            with self.assertRaisesRegex(module.DocsGraphError, "relationship limit"):
                module.cmd_derive(
                    SimpleNamespace(
                        root=str(root),
                        project="Fixture",
                        generator="test",
                        out=str(root / "docs-index.js"),
                    )
                )

    def test_derive_fails_closed_above_total_source_limit(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            module = load_module()
            self._write_artifact(root / "root.md", "root", "Root", [], "Body\n")

            with mock.patch.object(module, "SOURCE_TOTAL_LIMIT", 1):
                with self.assertRaisesRegex(module.DocsGraphError, "source byte limit"):
                    module.cmd_derive(
                        SimpleNamespace(
                            root=str(root),
                            project="Fixture",
                            generator="test",
                            out=str(root / "docs-index.js"),
                        )
                    )

    def test_derive_fails_closed_above_serialized_index_limit(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            module = load_module()
            self._write_artifact(root / "root.md", "root", "Root", [], "Body\n")

            with mock.patch.object(module, "INDEX_BYTE_LIMIT", 1):
                with self.assertRaisesRegex(module.DocsGraphError, "serialized index limit"):
                    module.cmd_derive(
                        SimpleNamespace(
                            root=str(root),
                            project="Fixture",
                            generator="test",
                            out=str(root / "docs-index.js"),
                        )
                    )

    def test_context_discards_untraversed_bodies_after_hashing(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            self._write_artifact(
                root / "root.md",
                "root",
                "Root",
                [{"to": "child", "rel": "depends-on"}],
                "## Root\n\nStable root snapshot.\n",
            )
            self._write_artifact(
                root / "child.md",
                "child",
                "Child",
                [],
                "## Child\n\nStable child snapshot.\n",
            )
            self._write_artifact(
                root / "detached.md",
                "detached",
                "Detached",
                [],
                "## Detached\n\nNot in the grounding traversal.\n",
            )
            module = load_module()
            verified_open = module._open_verified_binary
            reads = []

            def counted(path, *args, **kwargs):
                resolved = Path(path)
                if resolved.suffix == ".md":
                    reads.append(resolved.stem)
                return verified_open(path, *args, **kwargs)

            with mock.patch.object(module, "_open_verified_binary", side_effect=counted):
                packet = module.cmd_context(self._context_args(root))

            self.assertEqual(2, reads.count("root"))
            self.assertEqual(2, reads.count("child"))
            self.assertEqual(1, reads.count("detached"))
            for artifact_id in ("root", "child"):
                source = module.normalized_source(
                    module._read_source_bounded(root / f"{artifact_id}.md", artifact_id)[0]
                )
                self.assertTrue(
                    any(
                        chunk["artifactId"] == artifact_id
                        and chunk["text"] in source
                        for chunk in packet["chunks"]
                    )
                )
            self.assertFalse(
                any(chunk["artifactId"] == "detached" for chunk in packet["chunks"])
            )

    def test_context_cli_emits_opt_in_phase_timings_without_changing_packet(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            self._write_artifact(
                root / "root.md",
                "root",
                "Root",
                [],
                "## Root\n\nStable root snapshot.\n",
            )

            baseline = self._run_raw(
                root,
                "--id",
                "root",
                "--policy",
                "grounding",
                "--hops",
                "2",
                "--max-bytes",
                "8192",
            )
            result = self._run_raw(
                root,
                "--id",
                "root",
                "--policy",
                "grounding",
                "--hops",
                "2",
                "--max-bytes",
                "8192",
                "--timings",
            )

        self.assertEqual(0, baseline.returncode, baseline.stderr.decode("utf-8"))
        self.assertEqual(b"", baseline.stderr)
        self.assertEqual(0, result.returncode, result.stderr.decode("utf-8"))
        self.assertEqual(baseline.stdout, result.stdout)
        packet = json.loads(result.stdout.decode("utf-8"))
        diagnostics = json.loads(result.stderr.decode("utf-8"))
        self.assertEqual("grounding-packet/v1", packet["schemaVersion"])
        self.assertEqual("docs-context-timings/v1", diagnostics["schemaVersion"])
        self.assertEqual(
            {"scan", "traverse", "chunk", "serialize", "total"},
            set(diagnostics["phasesMilliseconds"]),
        )
        self.assertTrue(
            all(
                value >= 0
                for value in diagnostics["phasesMilliseconds"].values()
            )
        )

    def test_index_readers_close_existing_index_files(self):
        module = load_module()
        index = {
            "project": "Example",
            "artifacts": [
                {
                    "id": "root",
                    "status": "accepted",
                    "owner": "@owner",
                    "reviewBy": "2099-01-01",
                    "summary": "Test artifact.",
                }
            ],
        }
        source = "window.DOCS_INDEX = {0};".format(json.dumps(index))
        opened = mock.mock_open(read_data=source)
        artifact = {
            "id": "root",
            "status": "accepted",
            "owner": "@owner",
            "review-by": "2099-01-01",
            "summary": "Test artifact.",
        }

        with mock.patch.object(module.os.path, "exists", return_value=True), mock.patch(
            "builtins.open", opened
        ):
            project = module.project_identity("docs")
            drift = module.index_drift(
                SimpleNamespace(root="docs", out=None),
                [artifact],
            )

        self.assertEqual("Example", project)
        self.assertEqual([], drift)
        self.assertEqual(2, opened.return_value.__enter__.call_count)
        self.assertEqual(2, opened.return_value.__exit__.call_count)

    def test_context_rejects_source_changed_between_graph_hash_and_chunking(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            source_path = root / "root.md"
            self._write_artifact(
                source_path,
                "root",
                "Root",
                [],
                "## Root\n\nInitial snapshot.\n",
            )
            module = load_module()
            traverse = module.traverse_context

            def mutate_after_traversal(*args, **kwargs):
                result = traverse(*args, **kwargs)
                source_path.write_text(
                    source_path.read_text(encoding="utf-8").replace(
                        "Initial snapshot.", "Mutated snapshot."
                    ),
                    encoding="utf-8",
                )
                return result

            with mock.patch.object(
                module, "traverse_context", side_effect=mutate_after_traversal
            ):
                with self.assertRaises(module.DocsGraphError) as raised:
                    module.cmd_context(self._context_args(root))

            self.assertEqual("SOURCE_CHANGED_DURING_READ", raised.exception.code)

    def test_derive_rejects_frontmatter_changed_between_metadata_and_source_reads(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            source_path = root / "root.md"
            self._write_artifact(
                source_path,
                "root",
                "Root",
                [],
                "## Root\n\nInitial snapshot.\n",
            )
            module = load_module()
            scan = module.scan

            def mutate_after_metadata(*args, **kwargs):
                result = scan(*args, **kwargs)
                source_path.write_text(
                    source_path.read_text(encoding="utf-8").replace(
                        'title: "Root"', 'title: "Changed"'
                    ),
                    encoding="utf-8",
                )
                return result

            with mock.patch.object(module, "scan", side_effect=mutate_after_metadata):
                with self.assertRaises(module.DocsGraphError) as raised:
                    module.cmd_derive(
                        SimpleNamespace(
                            root=str(root),
                            project="Snapshot",
                            generator="test",
                            out=None,
                        )
                    )

            self.assertEqual("SOURCE_CHANGED_DURING_READ", raised.exception.code)

    def test_derive_revalidates_the_complete_corpus_before_atomic_replace(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            first_path = root / "a.md"
            second_path = root / "b.md"
            output_path = root / "docs-index.js"
            self._write_artifact(first_path, "a", "A", [], "## A\n\nInitial A.\n")
            self._write_artifact(second_path, "b", "B", [], "## B\n\nInitial B.\n")
            output_path.write_text("sentinel", encoding="utf-8")
            module = load_module()
            read_source = module._read_source_bounded
            reads = []

            def mutate_first_after_second_snapshot(path, artifact_id):
                result = read_source(path, artifact_id)
                reads.append(artifact_id)
                if reads == ["a", "b"]:
                    first_path.write_text(
                        first_path.read_text(encoding="utf-8").replace(
                            "Initial A.", "Mutated A."
                        ),
                        encoding="utf-8",
                    )
                return result

            with mock.patch.object(
                module,
                "_read_source_bounded",
                side_effect=mutate_first_after_second_snapshot,
            ):
                with self.assertRaises(module.DocsGraphError) as raised:
                    module.cmd_derive(
                        SimpleNamespace(
                            root=str(root),
                            project="Snapshot",
                            generator="test",
                            out=str(output_path),
                        )
                    )

            self.assertEqual("SOURCE_CHANGED_DURING_READ", raised.exception.code)
            self.assertEqual("sentinel", output_path.read_text(encoding="utf-8"))

    def test_same_size_source_swap_is_rejected_before_bytes_are_trusted(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source_path = root / "source.md"
            replacement_path = root / "replacement.md"
            source_path.write_text("original", encoding="utf-8")
            replacement_path.write_text("replaced", encoding="utf-8")
            module = load_module()
            real_open = module.os.open
            swapped = False

            def swap_before_open(path, flags):
                nonlocal swapped
                if not swapped and Path(path) == source_path:
                    os.replace(replacement_path, source_path)
                    swapped = True
                return real_open(path, flags)

            with mock.patch.object(module.os, "open", side_effect=swap_before_open):
                with self.assertRaises(module.DocsGraphError) as raised:
                    module._read_source_bounded(str(source_path), "source")

            self.assertEqual("SOURCE_CHANGED_DURING_READ", raised.exception.code)

    def test_parallel_context_scan_bounds_workers_and_preserves_path_order(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            for index in range(17):
                self._write_artifact(
                    root / f"{index:02d}.md",
                    f"artifact-{index:02d}",
                    f"Artifact {index:02d}",
                    [],
                    f"## Artifact {index:02d}\n",
                )
            module = load_module()
            real_executor = module.concurrent.futures.ThreadPoolExecutor
            real_read = module._read_context_candidate
            worker_counts = []

            class CapturingExecutor:
                def __init__(self, max_workers):
                    worker_counts.append(max_workers)
                    self.inner = real_executor(max_workers=max_workers)

                def __enter__(self):
                    self.inner.__enter__()
                    return self

                def __exit__(self, *args):
                    return self.inner.__exit__(*args)

                def map(self, function, candidates):
                    return self.inner.map(function, candidates)

            def complete_out_of_order(candidate):
                relative_path = candidate[0][1]
                time.sleep((17 - int(Path(relative_path).stem)) * 0.001)
                return real_read(candidate)

            with mock.patch.object(
                module.concurrent.futures,
                "ThreadPoolExecutor",
                CapturingExecutor,
            ), mock.patch.object(
                module,
                "_read_context_candidate",
                side_effect=complete_out_of_order,
            ):
                artifacts, problems, _, _ = module.scan_context(str(root))

            self.assertEqual([], problems)
            self.assertEqual([16], worker_counts)
            self.assertEqual(
                [f"artifact-{index:02d}" for index in range(17)],
                [artifact["id"] for artifact in artifacts],
            )

    def test_python_38_syntax_floor(self):
        source = SCRIPT.read_text(encoding="utf-8")

        ast.parse(source, filename=str(SCRIPT), feature_version=(3, 8))

    def test_canonical_json_and_hash_match_independent_fixtures(self):
        module = load_module()
        fixture = json.loads(
            (REPO / "tests" / "docs_explorer" / "canonical-hash-v1.json").read_text(
                encoding="utf-8"
            )
        )

        for vector in fixture["vectors"]:
            canonical = module.canonical_json(vector["value"])
            self.assertEqual(vector["canonical"], canonical, vector["name"])
            self.assertEqual(
                vector["sha256"],
                hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
                vector["name"],
            )

    def test_context_output_is_utf8_and_frontmatter_is_not_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            self._write_artifact(
                root / "root.md",
                "root",
                "Racine é",
                [],
                "## Résumé\n\nCafé et naïveté.\n",
            )

            result = self._run_raw(
                root,
                "--id",
                "root",
                "--query",
                "café",
                "--max-bytes",
                "8192",
            )

            self.assertEqual(0, result.returncode, result.stderr.decode("utf-8"))
            self.assertEqual(b"", result.stderr)
            packet = json.loads(result.stdout.decode("utf-8"))
            evidence = "\n".join(chunk["text"] for chunk in packet["chunks"])
            self.assertIn("Café", evidence)
            self.assertNotIn("owner:", evidence)
            self.assertNotIn("review-by:", evidence)

    def test_oversized_unicode_line_is_split_on_utf8_boundaries(self):
        module = load_module()
        source = "## Long\n\n" + ("😀" * 40000)
        artifact = {"id": "root", "_path": "docs/root.md", "title": "Root"}

        chunks = module.markdown_chunks(artifact, source, 0, -1, [])

        self.assertGreater(len(chunks), 1)
        for chunk in chunks:
            encoded = chunk["text"].encode("utf-8")
            self.assertLessEqual(len(encoded), module.CONTEXT_LIMITS["chunkBytes"])
            self.assertEqual(chunk["sha256"], hashlib.sha256(encoded).hexdigest())

    def test_request_validation_error_precedence_and_exit_codes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            cases = [
                (["--id", "missing", "--max-bytes", "1"], 2, "BUDGET_OUT_OF_RANGE"),
                (["--id", "missing", "--policy", "unknown"], 2, "POLICY_UNSUPPORTED"),
                (["--id", "missing", "--hops", "3"], 2, "HOPS_OUT_OF_RANGE"),
                (["--id", "missing"], 2, "ROOT_NOT_FOUND"),
            ]
            for arguments, expected_exit, expected_code in cases:
                with self.subTest(code=expected_code):
                    result = self._run_raw(root, *arguments)
                    self.assertEqual(expected_exit, result.returncode)
                    self.assertEqual(b"", result.stdout)
                    self.assertEqual(
                        expected_code,
                        json.loads(result.stderr.decode("utf-8"))["error"]["code"],
                    )

    def test_resource_limits_have_exact_n_minus_one_n_n_plus_one_oracles(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            self._write_artifact(
                root / "root.md",
                "root",
                "Root",
                [{"to": "child", "rel": "depends-on"}],
                "## Root\n\nBody.\n",
            )
            self._write_artifact(
                root / "child.md", "child", "Child", [], "## Child\n\nBody.\n"
            )
            source_sizes = [
                len(path.read_bytes()) for path in (root / "root.md", root / "child.md")
            ]
            module = load_module()
            generated_chunks = sum(
                len(
                    module.markdown_chunks(
                        {"id": path.stem, "_path": f"docs/{path.name}"},
                        module.normalized_source(path.read_text(encoding="utf-8")),
                        0,
                        0,
                        [],
                    )
                )
                for path in (root / "root.md", root / "child.md")
            )
            scenarios = [
                ("artifacts", 2, "SCAN_LIMIT_EXCEEDED"),
                ("relationships", 1, "SCAN_LIMIT_EXCEEDED"),
                ("fileBytes", max(source_sizes), "SOURCE_FILE_TOO_LARGE"),
                ("admittedSourceBytes", sum(source_sizes), "SCAN_LIMIT_EXCEEDED"),
                ("generatedChunks", generated_chunks, "SCAN_LIMIT_EXCEEDED"),
            ]

            for name, boundary, expected in scenarios:
                for delta in (-1, 0, 1):
                    with self.subTest(limit=name, delta=delta):
                        current = load_module()
                        with mock.patch.dict(
                            current.CONTEXT_LIMITS, {name: boundary + delta}
                        ):
                            if delta == -1:
                                with self.assertRaises(
                                    current.DocsGraphError
                                ) as raised:
                                    current.cmd_context(self._context_args(root))
                                self.assertEqual(expected, raised.exception.code)
                            else:
                                packet = current.cmd_context(self._context_args(root))
                                self.assertEqual(2, packet["coverage"]["artifactsScanned"])
                                self.assertEqual(
                                    1, packet["coverage"]["relationshipsScanned"]
                                )

    def test_packet_envelope_accepts_exact_budget_and_rejects_one_byte_less(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            self._write_artifact(
                root / "root.md", "root", "Root", [], "## Root\n\nBody.\n"
            )
            module = load_module()
            with mock.patch.object(module, "PACKET_MIN_BYTES", 1), mock.patch.object(
                module, "markdown_chunks", return_value=[]
            ):
                packet = module.cmd_context(self._context_args(root, max_bytes=100000))
                boundary = packet["budget"]["bytesUsed"]
                while True:
                    packet = module.cmd_context(
                        self._context_args(root, max_bytes=boundary)
                    )
                    updated = packet["budget"]["bytesUsed"]
                    if updated == boundary:
                        break
                    boundary = updated
                self.assertEqual(boundary, packet["budget"]["bytesUsed"])
                accepted = module.cmd_context(
                    self._context_args(root, max_bytes=boundary + 1)
                )
                self.assertLessEqual(accepted["budget"]["bytesUsed"], boundary + 1)
                with self.assertRaises(module.DocsGraphError) as raised:
                    module.cmd_context(
                        self._context_args(root, max_bytes=boundary - 1)
                    )
            self.assertEqual("BUDGET_TOO_SMALL", raised.exception.code)

    def test_envelope_and_budget_errors_beat_generated_chunk_limit(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            self._write_artifact(root / "root.md", "root", "Root", [], "## Root\n\nBody.\n")

            module = load_module()
            args = self._context_args(root, max_bytes=100)
            with mock.patch.object(module, "PACKET_MIN_BYTES", 1), mock.patch.dict(
                module.CONTEXT_LIMITS, {"generatedChunks": 0}
            ):
                with self.assertRaises(module.DocsGraphError) as raised:
                    module.cmd_context(args)
            self.assertEqual("BUDGET_TOO_SMALL", raised.exception.code)

            module = load_module()
            args = self._context_args(root, max_bytes=100)
            with mock.patch.object(module, "PACKET_MIN_BYTES", 1), mock.patch.object(
                module, "PACKET_MAX_BYTES", 100
            ), mock.patch.dict(module.CONTEXT_LIMITS, {"generatedChunks": 0}):
                with self.assertRaises(module.DocsGraphError) as raised:
                    module.cmd_context(args)
            self.assertEqual("ENVELOPE_TOO_LARGE", raised.exception.code)

    def test_scan_rejects_symlink_sources_without_following_them(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / "linked.md"
            path.write_text("not read", encoding="utf-8")
            fake_stat = SimpleNamespace(
                st_mode=module.stat.S_IFLNK,
                st_file_attributes=0,
            )
            with mock.patch.object(module.os, "lstat", return_value=fake_stat), mock.patch(
                "builtins.open", side_effect=AssertionError("symlink should not be opened")
            ):
                artifacts, problems = module.scan(str(root), metadata_only=True)

        self.assertEqual([], artifacts)
        self.assertEqual("graph source is not a regular file", problems[0]["problem"])

    def test_scan_rejects_directory_symlink_without_traversing_outside_root(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            root = base / "docs"
            outside = base / "outside"
            root.mkdir()
            outside.mkdir()
            self._write_artifact(
                outside / "escaped.md",
                "escaped",
                "Escaped",
                [],
                "## Escaped\n\nOutside root.\n",
            )
            link = root / "linked-directory"
            try:
                link.symlink_to(outside, target_is_directory=True)
            except (NotImplementedError, OSError) as exc:
                self.skipTest(f"directory symlinks unavailable: {exc}")

            artifacts, problems = module.scan(str(root), metadata_only=True)

        self.assertEqual([], artifacts)
        self.assertTrue(
            any(
                problem["file"].endswith("linked-directory")
                and problem["problem"] == "graph directory escapes the approved root"
                for problem in problems
            )
        )

    def test_windows_reparse_attribute_is_treated_as_an_escape_boundary(self):
        module = load_module()
        fake_stat = SimpleNamespace(st_file_attributes=0x400)

        with mock.patch.object(module.os, "lstat", return_value=fake_stat):
            self.assertTrue(module._is_reparse_point("junction"))

    def test_atomic_append_rejects_link_destination_before_rewrite(self):
        module = load_module()
        fake_stat = SimpleNamespace(
            st_mode=module.stat.S_IFLNK,
            st_file_attributes=0,
        )

        with tempfile.TemporaryDirectory() as temp:
            destination = Path(temp) / "health-history.jsonl"
            with mock.patch.object(module.os.path, "lexists", return_value=True), mock.patch.object(
                module.os, "stat", return_value=fake_stat
            ), mock.patch.object(
                module, "_atomic_write_text", side_effect=AssertionError("must not rewrite")
            ):
                with self.assertRaises(module.DocsGraphError) as raised:
                    module._atomic_append_text(destination, "{}\n")

        self.assertEqual("SOURCE_WRITE_REJECTED", raised.exception.code)

    def test_atomic_append_serializes_concurrent_writers_without_losing_lines(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temp:
            destination = Path(temp) / "health-history.jsonl"
            lines = [json.dumps({"writer": index}) + "\n" for index in range(24)]

            with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
                list(executor.map(lambda line: module._atomic_append_text(destination, line), lines))

            actual = destination.read_text(encoding="utf-8").splitlines()

        self.assertEqual(24, len(actual))
        self.assertEqual(set(range(24)), {json.loads(line)["writer"] for line in actual})

    def test_stub_rejects_malformed_link_argument(self):
        module = load_module()
        args = SimpleNamespace(
            link=["missing-relation"],
            id="stub",
            title="Stub",
            type="doc",
            status="draft",
            owner="@owner",
            tag=[],
            review_days=90,
            summary="Stub.",
            file="unused.md",
        )

        with self.assertRaisesRegex(SystemExit, "to:rel"):
            module.cmd_stub(args)

    def test_error_writer_redacts_complex_details_and_caps_output(self):
        module = load_module()
        target = SimpleNamespace(buffer=io.BytesIO())
        error = module.DocsGraphError(
            "INTERNAL_ERROR",
            "An unexpected internal error occurred.",
            {"exceptionType": "RuntimeError", "secret": {"token": "do-not-emit"}},
            1,
        )

        with mock.patch.object(module.sys, "stderr", target):
            module.write_context_error(error)

        payload = json.loads(target.buffer.getvalue().decode("utf-8"))
        self.assertEqual("RuntimeError", payload["error"]["details"]["exceptionType"])
        self.assertNotIn("secret", payload["error"]["details"])
        self.assertLessEqual(
            len(target.buffer.getvalue()), module.CONTEXT_LIMITS["stderrBytes"]
        )

    def test_context_internal_error_does_not_emit_exception_message_secrets_or_paths(self):
        module = load_module()
        stderr = SimpleNamespace(buffer=io.BytesIO())
        stdout = SimpleNamespace(buffer=io.BytesIO())
        seeded_path = r"C:\Users\private-user\repo\secret.md"  # machine-path-ok: the path IS the scrub fixture
        seeded_token = "ghp_seeded-secret-token"
        seeded_user = "private-user"
        failure = RuntimeError(
            f"failed for {seeded_user} at {seeded_path} using {seeded_token}"
        )

        with mock.patch.object(module, "cmd_context", side_effect=failure), mock.patch.object(
            module.sys,
            "argv",
            ["docs-graph.py", "context", "--id", "root"],
        ), mock.patch.object(module.sys, "stderr", stderr), mock.patch.object(
            module.sys, "stdout", stdout
        ):
            exit_code = module.main()

        raw = stderr.buffer.getvalue().decode("utf-8")
        payload = json.loads(raw)
        self.assertEqual(1, exit_code)
        self.assertEqual("INTERNAL_ERROR", payload["error"]["code"])
        self.assertEqual(
            "RuntimeError", payload["error"]["details"]["exceptionType"]
        )
        self.assertNotIn(seeded_path, raw)
        self.assertNotIn(seeded_token, raw)
        self.assertNotIn(seeded_user, raw)

    def _run_context(self, root, artifact_id, max_bytes, cwd=None):
        result = self._run_raw(
            root,
            "--id",
            artifact_id,
            "--query",
            "retry contract",
            "--policy",
            "grounding",
            "--hops",
            "2",
            "--max-bytes",
            str(max_bytes),
            cwd=cwd,
        )
        self.assertEqual(0, result.returncode, result.stderr.decode("utf-8"))
        self.assertEqual(b"", result.stderr)
        return json.loads(result.stdout.decode("utf-8"))

    def _run_raw(self, root, *arguments, cwd=None):
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--root",
                str(root),
                "context",
                *arguments,
            ],
            capture_output=True,
            check=False,
            cwd=cwd,
        )

    def _context_args(self, root, max_bytes=8192):
        return SimpleNamespace(
            root=str(root),
            id="root",
            query="",
            policy="grounding",
            hops=2,
            max_bytes=max_bytes,
            include_changes=False,
        )

    def _write_artifact(self, path, artifact_id, title, links, body):
        link_lines = "\n".join(
            f"  - {{ to: {link['to']}, rel: {link['rel']} }}" for link in links
        )
        links_block = f"links:\n{link_lines}" if links else "links: []"
        path.write_text(
            f"""---
id: {artifact_id}
title: "{title}"
type: design
status: accepted
owner: "@owner"
tags: [test]
{links_block}
review-by: 2099-01-01
review-suggested: []
summary: >-
  Test artifact.
---

{body}""",
            encoding="utf-8",
        )


class ValidateGateSemanticsTests(unittest.TestCase):
    """FR-056. `validate` failed on ANY finding, so a correct V16 propagation reddened CI
    until every flagged owner responded — making the rational move 'skip the propagation'.
    Defects (fixable by the author before pushing) must fail; suggestions (cleared by the
    NEIGHBOUR'S owner, on a human timescale) must warn. Each test below was observed
    failing on the pre-fix code."""

    ART = """---
id: {aid}
title: "{aid}"
type: doc
status: accepted
owner: "@owner"
tags: [test]
links:
  - {{ to: {target}, rel: relates-to }}
review-by: 2099-01-01
review-suggested: {flag}
summary: >-
  Fixture artifact for the validate gate.
---

# {aid}
"""

    def _build(self, temp, flag="[]", target_b="a", derive=True):
        root = Path(temp) / "docs"
        root.mkdir(parents=True)
        (root / "a.md").write_text(
            self.ART.format(aid="a", target="b", flag=flag), encoding="utf-8")
        (root / "b.md").write_text(
            self.ART.format(aid="b", target=target_b, flag="[]"), encoding="utf-8")
        if derive:
            # Derive AFTER the mutation so index drift is not an accidental second finding.
            subprocess.run([sys.executable, str(SCRIPT), "--root", str(root), "derive"],
                           capture_output=True, check=True, timeout=60)
        return root

    def _validate(self, root, *extra):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(root), "validate", *extra],
            capture_output=True, text=True, timeout=60)

    def test_clean_graph_passes(self):
        with tempfile.TemporaryDirectory() as temp:
            result = self._validate(self._build(temp))
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_review_suggested_flag_alone_does_not_fail_the_gate(self):
        """The whole point: propagating a material change must not break the build."""
        flag = '[{ by: other, on: 2026-01-01, reason: "contract changed" }]'
        with tempfile.TemporaryDirectory() as temp:
            result = self._validate(self._build(temp, flag=flag))
            self.assertEqual(0, result.returncode,
                             "a V16 suggestion must warn, not fail:\n" + result.stderr)

    def test_the_flag_is_still_reported_when_it_only_warns(self):
        """A warn that is silent is worse than a failure (IO4/IO8)."""
        flag = '[{ by: other, on: 2026-01-01, reason: "contract changed" }]'
        with tempfile.TemporaryDirectory() as temp:
            result = self._validate(self._build(temp, flag=flag))
            self.assertIn('"flagged"', result.stdout)
            self.assertIn('"a"', result.stdout)
            self.assertIn("review-suggested", result.stderr)

    def test_gate_fail_restores_strictness_for_maintainers_who_want_it(self):
        flag = '[{ by: other, on: 2026-01-01, reason: "contract changed" }]'
        with tempfile.TemporaryDirectory() as temp:
            result = self._validate(self._build(temp, flag=flag), "--gate", "fail")
            self.assertEqual(1, result.returncode,
                             "--gate fail must still treat a suggestion as an error")

    def test_a_dangling_link_still_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            root = self._build(temp, target_b="does-not-exist")
            result = self._validate(root)
            self.assertEqual(1, result.returncode, "a dangling link is a defect")
            self.assertIn("defect", result.stderr)

    def test_index_drift_still_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            root = self._build(temp)          # derives a matching index...
            (root / "c.md").write_text(       # ...then adds an artifact without re-deriving
                self.ART.format(aid="c", target="a", flag="[]"), encoding="utf-8")
            result = self._validate(root)
            self.assertEqual(1, result.returncode, "index drift is a defect (V11)")

    def test_an_orphan_still_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir(parents=True)
            (root / "lonely.md").write_text("""---
id: lonely
title: "lonely"
type: doc
status: accepted
owner: "@owner"
tags: [test]
links: []
review-by: 2099-01-01
review-suggested: []
summary: >-
  No inbound and no outbound edges.
---
""", encoding="utf-8")
            subprocess.run([sys.executable, str(SCRIPT), "--root", str(root), "derive"],
                           capture_output=True, check=True, timeout=60)
            result = self._validate(root)
            self.assertEqual(1, result.returncode, "an orphan is a defect (V10)")


class DeriveOptInWriteTests(unittest.TestCase):
    """pack-onoff-analysis.html #3 (class PK-03, F-6): 23 of 54 pack-on cells in one grid
    added docs/docs-index.js into repos that never asked for it -- a skill's own closing
    'sync the derived index' convention running `derive` with no --root (the documented
    invocation) in a repo that had no Docs Explorer yet. `derive` must not seed docs/ and
    docs-index.js in a product tree the repo never opted into; an explicit --out is a
    direct ask and bypasses the check, unchanged."""

    def _derive(self, cwd, *extra):
        return subprocess.run([sys.executable, str(SCRIPT), "derive", *extra],
                              cwd=str(cwd), capture_output=True, text=True, timeout=60)

    def test_derive_skips_the_write_in_a_fresh_repo_with_no_explorer(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            result = self._derive(repo)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertFalse((repo / "docs" / "docs-index.js").exists(),
                             "docs-index.js must not be seeded unasked (PK-03)")

    def test_derive_proceeds_when_the_explorer_already_exists(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            docs = repo / "docs"
            docs.mkdir()
            (docs / "index.html").write_text("<html>explorer</html>", encoding="utf-8")
            result = self._derive(repo)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertTrue((docs / "docs-index.js").exists(),
                            "an already-opted-in repo (docs/index.html present) still gets "
                            "its index derived")

    def test_derive_proceeds_when_docs_index_js_already_exists(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            docs = repo / "docs"
            docs.mkdir()
            (docs / "docs-index.js").write_text("window.DOCS_INDEX = {};", encoding="utf-8")
            result = self._derive(repo)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            content = (docs / "docs-index.js").read_text(encoding="utf-8")
            self.assertIn("docs-index/v2", content, "a pre-existing index is refreshed")

    def test_explicit_out_is_a_direct_ask_and_bypasses_the_check(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            dst = repo / "elsewhere" / "index.js"
            result = self._derive(repo, "--out", str(dst))
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertTrue(dst.exists(), "an explicit --out is honoured even in a fresh repo")


class SurfaceAdmissionTests(unittest.TestCase):
    """CTRL-G. Surface discovery counted only the files whose title it could read and dropped
    the rest without a trace, so one transient read fault among 101 surfaces returned 100 and
    the fail-closed limit never fired (the flaky surface-limit test). Every surface is now counted
    on admission and every fault is a finding. docs/investigations/surface-limit-flake.md.
    The fault tests were observed failing on the pre-fix code."""

    FAULTY = "tool-050.html"

    def _surfaces(self, root, count):
        root.mkdir(parents=True, exist_ok=True)
        for index in range(count):
            (root / f"tool-{index:03d}.html").write_text(f"<title>Tool {index}</title>", encoding="utf-8")

    def _failing(self, real, name, error):
        def call(path, *args, **kwargs):
            if os.fspath(path).endswith(name):
                if isinstance(error, OSError) and error.filename is None:
                    error.filename = os.fspath(path)   # as a real OS error carries it
                raise error
            return real(path, *args, **kwargs)
        return call

    def _assert_limit(self, module, root, patch):
        with patch, self.assertRaises(module.DocsGraphError) as captured:
            module.discover_html_surfaces(str(root), [], [])
        self.assertEqual("SURFACE_LIMIT_EXCEEDED", captured.exception.code)

    def test_a_read_fault_cannot_lower_the_surface_count(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            self._surfaces(root, module.SURFACE_LIMIT + 1)
            fault = self._failing(os.open, self.FAULTY, PermissionError(13, "in use by another process"))
            self._assert_limit(module, root, mock.patch.object(module.os, "open", side_effect=fault))

    def test_an_lstat_fault_cannot_lower_the_surface_count(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            self._surfaces(root, module.SURFACE_LIMIT + 1)
            fault = self._failing(os.lstat, self.FAULTY, PermissionError(13, "in use by another process"))
            self._assert_limit(module, root, mock.patch.object(module.os, "lstat", side_effect=fault))

    def test_a_source_change_during_read_cannot_lower_the_surface_count(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            self._surfaces(root, module.SURFACE_LIMIT + 1)
            changed = module._SourceChangedError("source changed during read")
            fault = self._failing(module._verify_open_snapshot, self.FAULTY, changed)
            self._assert_limit(module, root, mock.patch.object(module, "_verify_open_snapshot", side_effect=fault))

    def test_an_unreadable_surface_under_the_limit_is_a_finding(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            self._surfaces(root, 5)
            (root / "tool-004.html").rename(root / self.FAULTY)
            problems = []
            fault = self._failing(os.open, self.FAULTY, PermissionError(13, "in use by another process"))
            with mock.patch.object(module.os, "open", side_effect=fault):
                surfaces = module.discover_html_surfaces(str(root), [], problems)
        self.assertEqual(4, len(surfaces))
        self.assertEqual(1, len(problems), problems)
        self.assertTrue(problems[0]["file"].endswith(self.FAULTY), problems)
        self.assertIn("PermissionError", problems[0]["problem"])

    def test_a_directory_that_cannot_be_listed_is_a_finding(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            self._surfaces(root / "sub", 2)
            problems = []
            fault = self._failing(os.scandir, "sub", PermissionError(13, "denied"))
            with mock.patch.object(module.os, "scandir", side_effect=fault):
                module.discover_html_surfaces(str(root), [], problems)
        self.assertEqual(1, len(problems), problems)
        self.assertTrue(problems[0]["file"].endswith("sub"), problems)
        self.assertIn("unreadable directory", problems[0]["problem"])

    def test_a_directory_whose_lstat_fails_is_a_finding(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            self._surfaces(root / "sub", 2)
            problems = []
            fault = self._failing(os.lstat, "sub", PermissionError(13, "denied"))
            with mock.patch.object(module.os, "lstat", side_effect=fault):
                module.discover_html_surfaces(str(root), [], problems)
        self.assertEqual(1, len(problems), problems)
        self.assertTrue(problems[0]["file"].endswith("sub"), problems)

    def test_a_title_read_that_cuts_a_character_keeps_the_title(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            head = b"<title>Big</title>"
            pad = b"a" * (module.SURFACE_TITLE_BYTES - len(head) - 1)
            (root / "big.html").write_bytes(head + pad + "é".encode("utf-8") + b"tail")
            problems = []
            surfaces = module.discover_html_surfaces(str(root), [], problems)
        self.assertEqual(["Big"], [surface["title"] for surface in surfaces])
        self.assertEqual([], problems)

    def test_a_file_of_exactly_the_cap_is_decoded_in_full(self):
        """A file whose size is the cap is complete, so a character cut at its end is invalid UTF-8,
        not a read that stopped mid-character. One byte of look-ahead tells the two apart."""
        module = load_module()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            head = b"<title>Cut</title>"
            pad = b"a" * (module.SURFACE_TITLE_BYTES - len(head) - 1)
            (root / "cut.html").write_bytes(head + pad + b"\xc3")
            problems = []
            module.discover_html_surfaces(str(root), [], problems)
        self.assertEqual(1, len(problems), problems)
        self.assertIn("UnicodeDecodeError", problems[0]["problem"])

    def test_validate_fails_closed_above_the_surface_limit(self):
        """validate now counts surfaces, so it stops above the limit as derive does (exit 4 is
        the error's code; outside `context` it propagates, as SCAN_LIMIT_EXCEEDED does)."""
        module = load_module()
        with tempfile.TemporaryDirectory() as temp:
            root = self._clean_docs(temp)
            self._surfaces(root, module.SURFACE_LIMIT + 1)
            with self.assertRaises(module.DocsGraphError) as captured:
                self._main(module, "--root", str(root), "validate")
        self.assertEqual("SURFACE_LIMIT_EXCEEDED", captured.exception.code)
        self.assertEqual(4, captured.exception.exit_code)

    def test_a_surface_that_is_not_utf8_is_a_finding(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            (root / "latin.html").write_bytes(b"<title>Caf\xe9</title>")
            problems = []
            module.discover_html_surfaces(str(root), [], problems)
        self.assertEqual(1, len(problems), problems)
        self.assertIn("UnicodeDecodeError", problems[0]["problem"])

    def test_at_most_one_open_per_admitted_surface(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            self._surfaces(root, 5)
            opened = []
            real = module._open_verified_binary

            def counting(path, *args, **kwargs):
                opened.append(path)
                return real(path, *args, **kwargs)

            with mock.patch.object(module, "_open_verified_binary", side_effect=counting):
                module.discover_html_surfaces(str(root), [], [])
        self.assertLessEqual(len(opened), 5)
        self.assertEqual(len(opened), len(set(opened)))

    def _main(self, module, *argv):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(sys, "argv", ["docs-graph.py", *argv]), \
                mock.patch.object(sys, "stdout", out), mock.patch.object(sys, "stderr", err):
            try:
                module.main()
                code = 0
            except SystemExit as exit_:
                code = exit_.code
        return code, out.getvalue(), err.getvalue()

    def _clean_docs(self, temp):
        root = Path(temp) / "docs"
        root.mkdir()
        (root / "a.md").write_text(ValidateGateSemanticsTests.ART.format(aid="a", target="a", flag="[]"),
                                   encoding="utf-8")
        self._surfaces(root, 2)
        return root

    def test_validate_fails_on_an_unreadable_surface(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temp:
            root = self._clean_docs(temp)
            self.assertEqual(0, self._main(module, "--root", str(root), "derive")[0])
            self.assertEqual(0, self._main(module, "--root", str(root), "validate")[0])
            fault = self._failing(os.open, "tool-001.html", PermissionError(13, "in use by another process"))
            with mock.patch.object(module.os, "open", side_effect=fault):
                code, out, _ = self._main(module, "--root", str(root), "validate")
        self.assertEqual(1, code, out)
        problems = json.loads(out)["problems"]
        self.assertTrue(any("tool-001.html" in p["file"] and "PermissionError" in p["problem"]
                            for p in problems), problems)

    def test_validate_fails_on_a_markdown_directory_that_cannot_be_listed(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temp:
            root = self._clean_docs(temp)
            (root / "notes").mkdir()
            self.assertEqual(0, self._main(module, "--root", str(root), "derive")[0])
            fault = self._failing(os.scandir, "notes", PermissionError(13, "denied"))
            with mock.patch.object(module.os, "scandir", side_effect=fault):
                code, out, _ = self._main(module, "--root", str(root), "validate")
        self.assertEqual(1, code, out)
        self.assertTrue(any(p["file"].endswith("notes") for p in json.loads(out)["problems"]), out)

    def test_derive_reports_a_surface_finding_without_blocking(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temp:
            root = self._clean_docs(temp)
            fault = self._failing(os.open, "tool-001.html", PermissionError(13, "in use by another process"))
            with mock.patch.object(module.os, "open", side_effect=fault):
                code, _, err = self._main(module, "--root", str(root), "derive")
        self.assertEqual(0, code, err)
        self.assertIn("tool-001.html", err)
        self.assertIn("PermissionError", err)

    def test_the_explorer_reads_every_source_the_graph_admits(self):
        module = load_module()
        page = (REPO / "pack" / "templates" / "docs-explorer.template.html").read_text(encoding="utf-8")
        declared = page.split("const SOURCE_MAX_BYTES = ", 1)[1].split(";", 1)[0]
        factors = [int(factor) for factor in declared.split(" * ")]
        self.assertEqual(module.CONTEXT_LIMITS["fileBytes"], factors[0] * factors[1] * factors[2])

    def test_headroom_goes_red_before_the_limit_and_takes_the_smallest_reader(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "docs"
            root.mkdir()
            (root / "register.md").write_text("x" * 950, encoding="utf-8")

            def headroom():
                return subprocess.run([sys.executable, str(SCRIPT), "--root", str(root), "headroom"],
                                      capture_output=True, text=True, encoding="utf-8", check=False)

            wide = headroom()
            self.assertEqual(0, wide.returncode, wide.stdout + wide.stderr)
            (root / "index.html").write_text("      const SOURCE_MAX_BYTES = 1000;\n", encoding="utf-8")
            narrow = headroom()
            self.assertEqual(1, narrow.returncode, narrow.stdout + narrow.stderr)
            self.assertIn("register.md: 950 bytes, over nine tenths", narrow.stdout)
            (root / "index.html").write_text("      const SOURCE_MAX_BYTES=10*100;\n", encoding="utf-8")
            tight = headroom()
            self.assertEqual(1, tight.returncode, tight.stdout + tight.stderr)
            (root / "index.html").write_text("      const SOURCE_MAX_BYTES = limit;\n", encoding="utf-8")
            unreadable = headroom()
            self.assertNotEqual(0, unreadable.returncode)
            self.assertIn("DOCS.HEADROOM", unreadable.stderr)

    def test_a_flag_keeps_an_inline_key_on_one_line_and_takes_any_reason(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "register.md"
            path.write_text("---\nid: register\nreview-suggested: []\nsummary: s\n---\n\nbody\n", encoding="utf-8")
            reason = "pattern \\d changed\nsecond line"

            module.edit_frontmatter_flags(str(path), lambda flags, _fm: (
                flags + [{"by": "other", "on": "2099-01-01", "reason": reason}], 0))

            lines = path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(7, len(lines))
            self.assertEqual('review-suggested: [{ by: other, on: 2099-01-01, reason: "pattern \\d changed second line" }]',
                             lines[2])


if __name__ == "__main__":
    unittest.main()
