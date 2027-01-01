"""check_academy / release_check / 渲染归档输入的离线单元测试（只用临时目录，不联网、不读私有媒体）。"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import check_academy as ca  # noqa: E402
import release_check as rc  # noqa: E402

REQUIRED_IDS = ca.REQUIRED_HTML_IDS
BASE_REGISTRY = '''(function () {
  "use strict";
  const registry = {
    types: { principle: "原理讲解课", operation: "功能操作课", flow: "业务流程课" },
    products: [],
    paths: [
      { id: "user", audience: "普通用户", role: "客户联系人", recommended: true, lessons: ["DEMO-AAA-001"] }
    ]
  };
  window.academyRegistry = registry;
})();
'''
BASE_PRODUCT = '''academyRegistry.registerProduct({
  id: "demo",
  code: "DEMO",
  mediaPath: "DEMO",
  mediaVersion: "r01",
  name: "演示模块",
  subtitle: "演示副标题",
  reviewFolder: "演示",
  lessons: [
    {
      id: "DEMO-AAA-001",
      type: "operation",
      title: "演示课",
      duration: "01:00",
      seconds: 60.4,
      roles: ["普通用户"],
      audiences: ["普通用户"],
      chapters: [
        [0, "开场"],
        [30, "第二节"]
      ]
    }
  ]
});
'''


def base_html(extra_head: str = "", extra_body: str = "") -> str:
    ids = "".join(f'<div id="{i}"></div>' for i in REQUIRED_IDS)
    return (
        '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>演示</title>'
        '<link rel="stylesheet" href="academy.css">'
        '<script defer src="data/registry.js"></script><script defer src="data/demo.js"></script>'
        f'{extra_head}</head><body><img src="assets/totallink-logo.png">{ids}{extra_body}</body></html>'
    )


class Fixture:
    def __init__(self, root: Path):
        self.root = root
        (root / "data").mkdir(parents=True)
        (root / "assets" / "thumbs").mkdir(parents=True)
        (root / "assets" / "totallink-logo.png").write_bytes(b"png")
        (root / "assets" / "thumbs" / "DEMO-AAA-001.jpg").write_bytes(b"jpg")
        (root / "academy.css").write_text("body { color: #183247; }\n", encoding="utf-8")
        (root / "player.js").write_text('"use strict";\n', encoding="utf-8")
        (root / "index.html").write_text(base_html(), encoding="utf-8")
        (root / "data" / "registry.js").write_text(BASE_REGISTRY, encoding="utf-8")
        (root / "data" / "demo.js").write_text(BASE_PRODUCT, encoding="utf-8")

    def edit(self, rel: str, old: str, new: str) -> None:
        p = self.root / rel
        text = p.read_text(encoding="utf-8")
        assert old in text, (rel, old)
        p.write_text(text.replace(old, new, 1), encoding="utf-8")


class CheckAcademyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fx = Fixture(Path(self.tmp.name))

    def tearDown(self):
        self.tmp.cleanup()

    def errors(self) -> list[str]:
        errors, _ = ca.check_academy(self.fx.root, skip_fonts=True)
        return errors

    def test_valid_fixture_passes(self):
        self.assertEqual(self.errors(), [])

    def test_missing_thumbnail(self):
        (self.fx.root / "assets" / "thumbs" / "DEMO-AAA-001.jpg").unlink()
        self.assertTrue(any("DEMO-AAA-001" in e and "缩略图" in e for e in self.errors()))

    def test_duplicate_lesson_id(self):
        (self.fx.root / "data" / "dup.js").write_text(
            BASE_PRODUCT.replace('id: "demo"', 'id: "demo2"'), encoding="utf-8")
        self.fx.edit("index.html", "</head>", '<script defer src="data/dup.js"></script></head>')
        errs = self.errors()
        self.assertTrue(any("课号重复" in e for e in errs), errs)

    def test_chapters_must_increase_and_fit_duration(self):
        self.fx.edit("data/demo.js", '[0, "开场"],\n        [30, "第二节"]', '[40, "开场"],\n        [30, "第二节"]')
        self.assertTrue(any("严格递增" in e for e in self.errors()))
        self.fx.edit("data/demo.js", '[40, "开场"],\n        [30, "第二节"]', '[0, "开场"],\n        [99, "第二节"]')
        self.assertTrue(any("超过课程时长" in e for e in self.errors()))

    def test_duration_must_match_seconds(self):
        self.fx.edit("data/demo.js", 'duration: "01:00"', 'duration: "02:00"')
        self.assertTrue(any("不一致" in e for e in self.errors()))

    def test_data_file_must_be_included(self):
        (self.fx.root / "data" / "extra.js").write_text("// empty\n", encoding="utf-8")
        self.assertTrue(any("extra.js 未在 index.html 引入" in e for e in self.errors()))

    def test_missing_asset_reference(self):
        self.fx.edit("index.html", "</head>", '<link rel="preload" href="assets/fonts/nope.woff2" as="font"></head>')
        self.assertTrue(any("引用的静态资源不存在" in e and "nope.woff2" in e for e in self.errors()))

    def test_path_references_unknown_lesson_and_uncovered(self):
        self.fx.edit("data/registry.js", 'lessons: ["DEMO-AAA-001"]', 'lessons: ["DEMO-AAA-404"]')
        errs = self.errors()
        self.assertTrue(any("不存在的课号" in e for e in errs), errs)
        self.assertTrue(any("没有归入任何岗位路径" in e for e in errs), errs)

    def test_recommended_path_required(self):
        self.fx.edit("data/registry.js", "recommended: true, ", "")
        self.assertTrue(any("recommended" in e for e in self.errors()))

    def test_internal_marker_leak(self):
        self.fx.edit("index.html", "<title>演示</title>", "<title>演示 R03</title>")
        self.assertTrue(any("内部标记" in e for e in self.errors()))

    def test_duplicate_and_missing_html_id(self):
        self.fx.edit("index.html", '<div id="media"></div>', '<div id="media"></div><div id="media"></div>')
        self.assertTrue(any("重复 id" in e and "media" in e for e in self.errors()))
        self.fx.edit("index.html", '<div id="vctrl-speed"></div>', "")
        self.assertTrue(any("vctrl-speed" in e for e in self.errors()))

    def test_missing_glyphs_helper(self):
        cmap = {ord("a"): "a", 32: "space"}
        self.assertEqual(ca.missing_glyphs(cmap, {"a", " ", "b"}), ["b"])

    def test_font_files_checked_when_available(self):
        errors, notes = ca.check_academy(self.fx.root)
        try:
            import fontTools  # noqa: F401
            self.assertTrue(any("缺少字体子集" in e for e in errors), errors)
        except Exception:
            self.assertTrue(any("SKIP" in n for n in notes), notes)


class ReleaseCheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.academy = root / "academy"
        self.media = root / "media_root"
        Fixture(self.academy)
        d = self.media / "演示" / "DEMO-AAA-001"
        d.mkdir(parents=True)
        (d / "DEMO-AAA-001.mp4").write_bytes(b"mp4-v1")
        (d / "DEMO-AAA-001.srt").write_bytes(b"srt")
        (d / "封面.jpg").write_bytes(b"cover")
        (d / "DEMO-AAA-001-master.mp4").write_bytes(b"master")
        (d / "分轨").mkdir()
        (d / "分轨" / "mix.wav").write_bytes(b"wav")

    def tearDown(self):
        self.tmp.cleanup()

    def test_whitelist_paths_and_no_master(self):
        entries, state, errors = rc.build_release(self.academy, self.media)
        self.assertEqual(errors, [])
        paths = [p for p, _, _ in entries]
        for expected in ("index.html", "academy.css", "player.js", "data/registry.js", "data/demo.js",
                         "assets/totallink-logo.png", "assets/thumbs/DEMO-AAA-001.jpg",
                         "media/DEMO/DEMO-AAA-001/DEMO-AAA-001.mp4", "media/DEMO/DEMO-AAA-001/DEMO-AAA-001.srt",
                         "media/DEMO/DEMO-AAA-001/cover.jpg"):
            self.assertIn(expected, paths)
        self.assertFalse(any("master" in p or "分轨" in p or ".wav" in p for p in paths), paths)
        self.assertEqual(state["lessons"]["DEMO-AAA-001"]["mediaVersion"], "r01")

    def test_missing_media_source(self):
        (self.media / "演示" / "DEMO-AAA-001" / "DEMO-AAA-001.srt").unlink()
        _, _, errors = rc.build_release(self.academy, self.media)
        self.assertTrue(any("srt 源文件" in e for e in errors), errors)

    def test_compare_manifests(self):
        local = {"a": "1", "b": "2", "c": "3"}
        remote = rc.parse_manifest("1  ./a\n9  *b\n4  d\n")
        errs = rc.compare_manifests(local, remote)
        self.assertTrue(any("服务器缺少" in e and "c" in e for e in errs))
        self.assertTrue(any("白名单之外" in e and "d" in e for e in errs))
        self.assertTrue(any("哈希不一致" in e and "b" in e for e in errs))
        self.assertEqual(rc.compare_manifests({"a": "1"}, rc.parse_manifest("1  a\n")), [])

    def test_version_bump_required_when_media_changes(self):
        _, prev_state, _ = rc.build_release(self.academy, self.media)
        (self.media / "演示" / "DEMO-AAA-001" / "DEMO-AAA-001.mp4").write_bytes(b"mp4-v2")
        _, cur_state, _ = rc.build_release(self.academy, self.media)
        errs = rc.check_version_bumps(prev_state, cur_state)
        self.assertTrue(any("DEMO-AAA-001" in e and "mediaVersion" in e for e in errs), errs)
        self.fx_bump("r02")
        _, cur_state, _ = rc.build_release(self.academy, self.media)
        self.assertEqual(rc.check_version_bumps(prev_state, cur_state), [])

    def fx_bump(self, version: str):
        p = self.academy / "data" / "demo.js"
        p.write_text(p.read_text(encoding="utf-8").replace('mediaVersion: "r01"', f'mediaVersion: "{version}"'), encoding="utf-8")


class RenderArchiveTests(unittest.TestCase):
    RENDER = HERE.parent / "render"

    def test_render_inputs_present(self):
        for name in ("stage.html", "lines.txt", "timeline.json", "capture.mjs", "blends.py",
                     "assemble.py", "encode.py", "check_srt.py", "verify.py", "mobile.py", "audio_engine.py", "README.md", "run.sh"):
            self.assertTrue((self.RENDER / name).is_file(), name)
        paragraphs = (self.RENDER / "lines.txt").read_text(encoding="utf-8").strip().split("\n\n")
        lines = [l for p in paragraphs for l in p.splitlines()]
        timeline = json.loads((self.RENDER / "timeline.json").read_text(encoding="utf-8"))
        self.assertEqual(len(paragraphs), 14)
        self.assertEqual(len(lines), 84)
        self.assertEqual(len(timeline["cues"]), 152)
        self.assertAlmostEqual(timeline["total"], 627.12, places=2)
        stage = (self.RENDER / "stage.html").read_text(encoding="utf-8")
        for marker in ("cover-wrap", "topbar", "ktag", "ERP-SCH-001"):
            self.assertIn(marker, stage)
        encode = (self.RENDER / "encode.py").read_text(encoding="utf-8")
        self.assertIn("rounded_rectangle", encode)
        self.assertNotIn("chat-scratch", encode)


if __name__ == "__main__":
    unittest.main(verbosity=2)
