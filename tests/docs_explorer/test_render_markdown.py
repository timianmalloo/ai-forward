import contextlib
import importlib.util
import io
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "pack" / "scripts" / "render-markdown.py"


def load_module():
    spec = importlib.util.spec_from_file_location("render_markdown", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RenderMarkdownTests(unittest.TestCase):
    def setUp(self):
        self.module = load_module()
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)

    def test_RenderMarkdown_CommonStructure_ProducesSemanticHtml(self):
        markdown = """---
title: Hidden metadata
---
# Proposal

| Question | Recommendation |
|---|---|
| Scope? | Keep it small |

- One
- Two

`code` and **strong**.
"""
        rendered = self.module.render_markdown(markdown)
        self.assertIn("<h1>Proposal</h1>", rendered)
        self.assertIn("<table>", rendered)
        self.assertIn("<ul><li>One</li><li>Two</li></ul>", rendered)
        self.assertNotIn("Hidden metadata", rendered)

    def test_RenderMarkdown_RawHtmlAndUnsafeLink_EscapesContent(self):
        rendered = self.module.render_markdown(
            "# Safe\n\n<script>alert(1)</script>\n\n[click](javascript:alert(1))"
        )
        self.assertIn("&lt;script&gt;", rendered)
        self.assertNotIn("<script>", rendered)
        self.assertNotIn('href="javascript:', rendered)

    def test_Cli_DefaultOutput_WritesSiblingHtml(self):
        source = self.root / "proposal.md"
        source.write_text("# Proposal\n", encoding="utf-8")
        completed = subprocess.run(
            [sys.executable, str(SCRIPT), str(source)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(0, completed.returncode, completed.stderr)
        target = source.with_suffix(".html")
        self.assertTrue(target.exists())
        self.assertIn("<h1>Proposal</h1>", target.read_text(encoding="utf-8"))

    def test_Cli_AuthoredHtmlAtTheOutput_IsRefusedUnlessForced(self):
        source = self.root / "proposal.md"
        source.write_text("# Proposal\n", encoding="utf-8")
        output = self.root / "proposal.html"
        output.write_text("<p>an authored mockup</p>", encoding="utf-8")

        def render(*args):
            return subprocess.run([sys.executable, str(SCRIPT), str(source), *args],
                                  capture_output=True, text=True, encoding="utf-8", check=False)

        refused = render()
        self.assertEqual(3, refused.returncode, refused.stderr)
        self.assertIn("RENDER-MARKDOWN.REFUSED", refused.stderr)
        self.assertEqual("<p>an authored mockup</p>", output.read_text(encoding="utf-8"))
        self.assertEqual(0, render("--force").returncode)
        self.assertEqual(0, render().returncode)

    def test_Cli_APageThatOnlyQuotesTheMark_IsRefused(self):
        source = self.root / "proposal.md"
        source.write_text("# Proposal\n", encoding="utf-8")
        output = self.root / "proposal.html"
        quoting = "<!doctype html>\n<!-- " + self.module.RENDERED_MARKER + "x</div> -->\n<p>authored</p>\n"
        output.write_text(quoting, encoding="utf-8")
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(3, self.module.main([str(source)]))
        self.assertEqual(quoting, output.read_text(encoding="utf-8"))

    def test_Cli_APageThatAppearsWhileRendering_IsNotOverwritten(self):
        source = self.root / "proposal.md"
        source.write_text("# Proposal\n", encoding="utf-8")
        output = self.root / "proposal.html"
        render = self.module.render_document

        def render_while_another_writes(*args):
            output.write_text("<p>authored meanwhile</p>", encoding="utf-8")
            return render(*args)

        with mock.patch.object(self.module, "render_document", render_while_another_writes), \
                contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(3, self.module.main([str(source)]))
        self.assertEqual("<p>authored meanwhile</p>", output.read_text(encoding="utf-8"))

    def test_Cli_ARenderedPageWithWindowsLineEnds_IsRenderedAgain(self):
        source = self.root / "proposal.md"
        source.write_text("# Proposal\n", encoding="utf-8")
        output = self.root / "proposal.html"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0, self.module.main([str(source)]))
            output.write_bytes(output.read_bytes().replace(b"\n", b"\r\n"))
            source.write_text("# P\n", encoding="utf-8")
            self.assertEqual(0, self.module.main([str(source)]))
        page = output.read_bytes()
        self.assertIn(b"<h1>P</h1>", page)
        self.assertTrue(page.endswith(b"</html>\n"))

    def rendered_page(self):
        source = self.root / "proposal.md"
        source.write_text("# Proposal\n", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0, self.module.main([str(source)]))
        source.write_text("# Changed\n", encoding="utf-8")
        return source, self.root / "proposal.html"

    def test_Cli_APageThatChangesBeforeTheReplace_IsNotOverwritten(self):
        source, output = self.rendered_page()
        stage = self.module.tempfile.mkstemp

        def stage_while_another_writes(*args, **kwargs):
            output.write_text("<p>authored meanwhile</p>", encoding="utf-8")
            return stage(*args, **kwargs)

        with mock.patch.object(self.module.tempfile, "mkstemp", stage_while_another_writes), \
                contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(3, self.module.main([str(source)]))
        self.assertEqual("<p>authored meanwhile</p>", output.read_text(encoding="utf-8"))
        self.assertEqual([], list(self.root.glob(".proposal.html.*")))

    def test_Cli_AStoppedReRender_KeepsTheOldPage(self):
        source, output = self.rendered_page()
        old = output.read_bytes()
        with mock.patch.object(self.module.os, "replace", side_effect=OSError("stopped")), \
                contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(1, self.module.main([str(source)]))
        self.assertEqual(old, output.read_bytes())
        self.assertEqual([], list(self.root.glob(".proposal.html.*")))

    def test_Cli_AReRender_KeepsTheModeOfThePage(self):
        source, output = self.rendered_page()
        if os.name != "nt":
            os.chmod(output, 0o644)
        mode = stat.S_IMODE(output.stat().st_mode)
        with mock.patch.object(self.module.os, "chmod", wraps=os.chmod) as set_mode, \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0, self.module.main([str(source)]))
        self.assertEqual([mode], [call.args[1] for call in set_mode.call_args_list])
        self.assertEqual(mode, stat.S_IMODE(output.stat().st_mode))


if __name__ == "__main__":
    unittest.main()
