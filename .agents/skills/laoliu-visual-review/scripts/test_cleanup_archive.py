"""Regression cases for cleanup_archive.py using temporary directories only."""
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cleanup_archive as ca


def git(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


def quiet(fn, *args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = fn(*args)
    return code, out.getvalue(), err.getvalue()


class CleanupArchiveTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.repo = root / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q")
        git(self.repo, "config", "user.email", "test@example.com")
        git(self.repo, "config", "user.name", "test")
        # process directory with one tracked doc and ignored media
        proc = self.repo / "series/show/ep/审片01"
        proc.mkdir(parents=True)
        (proc / "说明.md").write_text("tracked doc\n", encoding="utf-8")
        (proc / "成片.mp4").write_bytes(b"x" * 2048)
        (self.repo / ".gitignore").write_text("*.mp4\n*.wav\n", encoding="utf-8")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-q", "-m", "init")
        # private target with a file and an external symlink
        self.private = root / "private/internal-selects/序章-R12-送审01"
        self.private.mkdir(parents=True)
        (self.private / "送审.mp4").write_bytes(b"y" * 1024)
        self.outside = root / "outside.bin"
        self.outside.write_bytes(b"keep")
        os.symlink(self.outside, self.private / "素材")
        self.tmp_target = root / "tmp/r1202.abc"
        self.tmp_target.mkdir(parents=True)
        (self.tmp_target / "cache.wav").write_bytes(b"z" * 512)
        self.work = root / "work"
        self.quarantine = root / "Trash/quarantine"
        self.maps = [
            f"{root / 'private'}=私有库",
            f"{root / 'tmp'}=private-tmp",
            f"{root / 'repo'}=仓库",
        ]

    def tearDown(self):
        self.tmp.cleanup()

    def manifest_args(self):
        return ca.argparse.Namespace(
            work=str(self.work), batch="测试批次", repo=str(self.repo), workers=2,
            date="2027-01-01", authorization="测试授权",
            target=[f"定稿目录={self.private}", f"本机临时={self.tmp_target}",
                    f"仓库过程稿={self.repo / 'series/show/ep/审片01'}"],
        )

    def move_args(self):
        return ca.argparse.Namespace(work=str(self.work), quarantine=str(self.quarantine),
                                     map=self.maps, dry_run=False)

    def verify_args(self, skip_hash=False):
        return ca.argparse.Namespace(work=str(self.work), quarantine=str(self.quarantine),
                                     workers=2, skip_hash=skip_hash)

    def test_manifest_move_verify(self):
        code, out, _ = quiet(ca.cmd_manifest, self.manifest_args())
        self.assertEqual(code, 0)
        self.assertIn("files=3", out)
        manifest = (self.work / "manifest.tsv").read_text(encoding="utf-8")
        self.assertNotIn("说明.md", manifest)          # tracked stays out
        self.assertIn("link\t0\t", manifest)           # symlink recorded as link
        self.assertIn("outside.bin", manifest)

        code, out, _ = quiet(ca.cmd_move, self.move_args())
        self.assertEqual(code, 0)
        # media moved, tracked doc restored, symlink target untouched
        self.assertFalse((self.private / "送审.mp4").exists())
        self.assertTrue((self.quarantine / "私有库/internal-selects/序章-R12-送审01/送审.mp4").is_file())
        self.assertFalse(self.tmp_target.exists())
        self.assertTrue((self.quarantine / "private-tmp/r1202.abc/cache.wav").is_file())
        self.assertTrue((self.repo / "series/show/ep/审片01/说明.md").is_file())
        self.assertFalse((self.repo / "series/show/ep/审片01/成片.mp4").exists())
        self.assertEqual(self.outside.read_bytes(), b"keep")
        self.assertTrue((self.quarantine / "README.txt").is_file())
        self.assertTrue((self.quarantine / "MANIFEST.tsv").is_file())
        self.assertEqual(ca.git_status(self.repo), "")

        code, out, err = quiet(ca.cmd_verify, self.verify_args())
        self.assertEqual(code, 0, err)
        self.assertIn("OK:", out)

        # tampering in quarantine is detected
        (self.quarantine / "private-tmp/r1202.abc/cache.wav").write_bytes(b"q" * 512)
        code, _, err = quiet(ca.cmd_verify, self.verify_args())
        self.assertEqual(code, 1)
        self.assertIn("sha256 mismatch", err)

    def test_unmapped_prefix_fails_before_moving(self):
        quiet(ca.cmd_manifest, self.manifest_args())
        args = self.move_args()
        args.map = [self.maps[0]]  # tmp target left unmapped
        code = None
        err = io.StringIO()
        try:
            with redirect_stdout(io.StringIO()), redirect_stderr(err):
                ca.cmd_move(args)
        except SystemExit as exc:
            code = exc.code
            message = str(exc)
        self.assertIsNotNone(code)
        self.assertIn("--map", message)
        self.assertTrue((self.private / "送审.mp4").exists())
        self.assertTrue((self.tmp_target / "cache.wav").exists())

    def test_verify_detects_source_left_behind(self):
        quiet(ca.cmd_manifest, self.manifest_args())
        quiet(ca.cmd_move, self.move_args())
        self.private.mkdir(parents=True, exist_ok=True)
        (self.private / "送审.mp4").write_bytes(b"duplicate")
        code, _, err = quiet(ca.cmd_verify, self.verify_args())
        self.assertEqual(code, 1)
        self.assertIn("source still exists", err)

    def test_dry_run_moves_nothing(self):
        quiet(ca.cmd_manifest, self.manifest_args())
        args = self.move_args()
        args.dry_run = True
        code, out, _ = quiet(ca.cmd_move, args)
        self.assertEqual(code, 0)
        self.assertIn("would move", out)
        self.assertTrue((self.private / "送审.mp4").exists())
        self.assertFalse(self.quarantine.exists())


if __name__ == "__main__":
    unittest.main()
