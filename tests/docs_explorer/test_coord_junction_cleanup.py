"""`coord worktree cleanup` keeps a tree that holds a reparse point, names the place, and removes nothing."""

from contextlib import redirect_stdout
import importlib.util
import io
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import time
import unittest
from unittest import mock


SCRIPTS = Path(__file__).resolve().parents[2] / "pack" / "scripts"
SPEC = importlib.util.spec_from_file_location("coord_core", SCRIPTS / "coord-core.py")
COORD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(COORD)


def is_junction(path):
    """os.path.isjunction needs Python 3.12; the reparse tag is readable on every version the pack runs on."""
    return os.lstat(path).st_reparse_tag == stat.IO_REPARSE_TAG_MOUNT_POINT


@unittest.skipUnless(os.name == "nt", "NTFS directory junction fixture")
class ReparseCleanupTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.sandbox = Path(temp.name).resolve()
        self.root = self.sandbox / "worktree"
        self.root.mkdir()

    def junction(self, link, target):
        subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", str(link), str(target)],
                       check=True, capture_output=True)
        self.assertTrue(is_junction(link))

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True, text=True).stdout

    def linked_tree(self):
        self.git("init", "--initial-branch=main")
        self.git("config", "core.hooksPath", str(self.sandbox / "no-hooks"))
        (self.root / ".gitignore").write_text(".tmp-tests/\n", encoding="utf-8")
        self.git("add", ".gitignore")
        self.git("-c", "user.name=Junction Test", "-c", "user.email=test@example.invalid", "commit", "-m", "fixture")
        linked = self.sandbox / "linked"
        self.git("worktree", "add", "-b", "fixture", str(linked))
        (linked / ".tmp-tests" / "real").mkdir(parents=True)
        return linked

    def cleanup(self, linked, remove, code=0):
        log = io.StringIO()
        with redirect_stdout(log):
            result = COORD.cmd_worktree(self.sandbox / "ledger", self.root, "cleanup",
                                        self.root, time.time(), remove=remove, only=linked)
        self.assertEqual(code, result, log.getvalue())
        return log.getvalue()

    def test_a_tree_that_holds_a_junction_is_named_and_kept(self):
        linked = self.linked_tree()
        outside = self.sandbox / "outside"
        outside.mkdir()
        for name, target in (("inward", linked / ".tmp-tests" / "real"), ("outward", outside)):
            link = linked / ".tmp-tests" / name
            self.junction(link, target)
            for remove in (False, True):
                said = self.cleanup(linked, remove)
                self.assertIn("KEEP", said, name)
                self.assertIn("reparse point", said, name)
                self.assertIn(".tmp-tests/" + name, said.replace("\\", "/"), name)
                self.assertTrue(is_junction(link), name)
            link.rmdir()   # the person removes the link; the tree is then cleaned as before
        self.cleanup(linked, True)
        self.assertFalse(linked.exists())
        self.assertTrue(outside.is_dir())

    def test_a_dry_run_prunes_nothing_when_a_tree_is_missing(self):
        linked = self.linked_tree()
        shutil.rmtree(linked)
        self.cleanup(linked, False)
        self.assertIn("linked", self.git("worktree", "list", "--porcelain"))

    def test_a_junction_made_after_the_first_scan_keeps_the_tree(self):
        linked = self.linked_tree()
        outside = self.sandbox / "outside"
        outside.mkdir()
        link = linked / ".tmp-tests" / "late"
        scan = COORD.first_reparse_point

        def scan_then_link(path):
            found = scan(path)
            if not os.path.lexists(link):
                self.junction(link, outside)
            return found

        with mock.patch.object(COORD, "first_reparse_point", scan_then_link):
            said = self.cleanup(linked, True, code=4)   # 4: a removal that was tried did not happen
        self.assertIn("reparse point", said)
        self.assertTrue(is_junction(link))

class DryRunTests(unittest.TestCase):
    def test_a_dry_run_leaves_the_index_of_a_sibling_tree_as_it_is(self):
        """`git status` may rewrite an index whose file times are old; a dry run changes nothing."""
        with tempfile.TemporaryDirectory() as temp:
            sandbox = Path(temp).resolve()
            primary, linked = sandbox / "primary", sandbox / "linked"
            primary.mkdir()

            def git(*args):
                subprocess.run(["git", "-C", str(primary), *args], check=True, capture_output=True)

            git("init", "--initial-branch=main")
            git("config", "core.hooksPath", str(sandbox / "no-hooks"))
            (primary / "tracked.txt").write_text("x\n", encoding="utf-8")
            git("add", "tracked.txt")
            git("-c", "user.name=Dry Run Test", "-c", "user.email=test@example.invalid", "commit", "-m", "fixture")
            git("worktree", "add", "-b", "sibling", str(linked))
            index = primary / ".git" / "worktrees" / "linked" / "index"
            before = index.read_bytes()
            os.utime(linked / "tracked.txt", (1_000_000_000, 1_000_000_000))
            log = io.StringIO()
            with redirect_stdout(log):
                COORD.cmd_worktree(sandbox / "ledger", primary, "cleanup", primary, time.time())
            self.assertIn("WOULD", log.getvalue())
            self.assertEqual(before, index.read_bytes())


if __name__ == "__main__":
    unittest.main()
