"""Archive regressions using repository files and synthetic fixtures only."""
import tempfile
import unittest
from pathlib import Path

from check_archive import check_characters, check_library_index
from check_archive import (PORTRAIT, R11, STEM, check_notes, check_portrait,
                           check_portrait_frames, check_portrait_text, check_text, hashes)
from check_subtitles import read_srt


class TestArchive(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fixture = Path(self.tmp.name) / "test.txt"
        self.srt = R11 / "序章·R11.srt"
        self.header = (R11 / "工程/fulltext.hpp").read_text()

    def test_library_links(self):
        root = self.fixture.parent
        self.fixture.touch()
        page = root/"index.html"
        page.write_text('<a href="test.txt"><img src="test.txt"></a>')
        check_library_index(root, ["test.txt"])
        with self.assertRaisesRegex(ValueError, "缩览"):
            check_library_index(root, ["other.png"])
        page.write_text('<img src="test.txt">')
        with self.assertRaisesRegex(ValueError, "原图链接"):
            check_library_index(root, ["test.txt"])

    def test_library_anchor(self):
        root = self.fixture.parent
        (root/"index.html").write_text('<a href="#change">历史对照</a>')
        with self.assertRaisesRegex(ValueError, "离线锚点"):
            check_library_index(root, [])

    def test_library_must_open_without_drafts(self):
        root = self.fixture.parent
        self.fixture.touch()
        (root/"index.html").write_text(
            '<a href="test.txt"><img src="test.txt"></a><a href="../候选/index.html">旧稿</a>')
        with self.assertRaisesRegex(ValueError, "离线链接"):
            check_library_index(root, ["test.txt"])

    def test_library_rejects_unapproved_manifest(self):
        root = self.fixture.parent
        (root/"清单.tsv").write_text("test")
        with self.assertRaisesRegex(ValueError, "清单不符"):
            check_characters(root)

    def test_reference(self):
        check_text(self.srt, self.header)

    def test_portrait(self):
        check_portrait(self.srt)

    def test_portrait_changed_both_tracks(self):
        self.fixture.write_text((PORTRAIT/(STEM+".srt")).read_text().replace("老刘", "老王", 1))
        header = (PORTRAIT/"工程/cues.hpp").read_text().replace("老刘", "老王", 1)
        with self.assertRaisesRegex(ValueError, "横竖屏.*第 1 条"):
            check_portrait_text(read_srt(self.srt, 501500), self.fixture, header)

    def test_portrait_missing_frame(self):
        rows = (PORTRAIT/"逐镜对时.csv").read_text()
        self.fixture.write_text(rows.replace("2,113,162,", "2,114,162,"))
        with self.assertRaisesRegex(ValueError, "第 2 段"):
            check_portrait_frames(self.fixture)

    def test_one_frame_shift(self):
        self.fixture.write_text(self.srt.read_text().replace("00:03:03,587", "00:03:03,620"))
        with self.assertRaisesRegex(ValueError, "第 46 条"):
            check_text(self.fixture, self.header)

    def test_order_regression_on_both_tracks(self):
        change = lambda t: t.replace("这两张订单", "这两张工单")
        self.fixture.write_text(change(self.srt.read_text()))
        with self.assertRaisesRegex(ValueError, "46 条须核对订单"):
            check_text(self.fixture, change(self.header))

    def test_overcorrection(self):
        self.fixture.write_text(self.srt.read_text().replace("工单", "订单"))
        with self.assertRaisesRegex(ValueError, "工单语境"):
            check_text(self.fixture, self.header.replace("工单", "订单"))

    def test_second_issue_same_time_was_merged(self):
        rows = (R11 / "批注对照.csv").read_text().splitlines()
        self.fixture.write_text("\n".join(r for r in rows if not r.startswith("1-5,")))
        with self.assertRaisesRegex(ValueError, "缺号"):
            check_notes(self.fixture)

    def test_duplicate_hash(self):
        self.fixture.write_text(("a"*64 + "  a.srt\n") * 2)
        with self.assertRaises(ValueError):
            hashes(self.fixture)


if __name__ == "__main__":
    unittest.main()
