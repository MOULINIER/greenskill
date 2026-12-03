"""Tests for code coverage accounting, score representativeness, and GS611 asset path filtering."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / ".claude" / "skills" / "greenskill-analyser" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from greenscan import output  # noqa: E402
from greenscan.engine import KNOWN_CODE_EXTS, ScanOptions, scan  # noqa: E402
from greenscan.lang import detect_language  # noqa: E402


def _make_lines(n: int, line: str) -> str:
    return "\n".join(f"{line}" for _ in range(n)) + "\n"


class CoverageAndRepresentativeness(unittest.TestCase):
    def test_full_coverage_ignores_non_code_files(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "app.py").write_text("x = 1\ny = 2\n\nz = x + y\n", encoding="utf-8")
            (root / "README.md").write_text(_make_lines(200, "Documentation line"), encoding="utf-8")
            (root / "package.json").write_text('{\n  "name": "demo",\n  "version": "1.0.0"\n}\n', encoding="utf-8")
            (root / "notes.txt").write_text(_make_lines(50, "plain text"), encoding="utf-8")
            (root / "logo.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 1024)

            res = scan([td], ScanOptions())
            self.assertEqual(res.coverage["supported_loc"], 3)
            self.assertEqual(res.coverage["unsupported_loc"], 0)
            self.assertEqual(res.coverage["ratio"], 1.0)
            self.assertEqual(res.coverage["unsupported_by_ext"], {})
            self.assertTrue(res.score["representative"])

    def test_low_coverage_marks_score_non_representative_across_formats(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            # 10 LOC of Python (supported) vs 90 LOC of Swift + GLSL (unsupported) -> 10% coverage
            (root / "tool.py").write_text(_make_lines(10, "val = 1"), encoding="utf-8")
            (root / "engine.swift").write_text(_make_lines(60, "let a = 1"), encoding="utf-8")
            (root / "shader.glsl").write_text(_make_lines(30, "vec3 p = vec3(1.0);"), encoding="utf-8")

            res = scan([td], ScanOptions())
            self.assertEqual(res.coverage["supported_loc"], 10)
            self.assertEqual(res.coverage["unsupported_loc"], 90)
            self.assertAlmostEqual(res.coverage["ratio"], 0.1, places=4)
            self.assertEqual(
                res.coverage["unsupported_by_ext"],
                {".swift": {"files": 1, "loc": 60}, ".glsl": {"files": 1, "loc": 30}},
            )
            self.assertFalse(res.score["representative"])
            self.assertIn("grade", res.score)
            self.assertIn("value", res.score)

            # JSON
            jdata = json.loads(output.render(res, "json"))
            self.assertEqual(jdata["coverage"], res.coverage)
            self.assertFalse(jdata["score"]["representative"])

            # SARIF
            sdata = json.loads(output.render(res, "sarif"))
            props = sdata["runs"][0]["properties"]
            self.assertEqual(props["coverage"], res.coverage)
            self.assertFalse(props["score"]["representative"])

            # text
            txt = output.render(res, "text")
            self.assertIn("score non représentatif (couverture 10 %)", txt)
            self.assertNotIn(f"score {res.score['grade']} (", txt)
            self.assertIn("couverture : 10 % (10/100 LOC)", txt)
            self.assertIn(".swift", txt)
            self.assertIn(".glsl", txt)

            # brief (one coverage header line)
            brf = output.render(res, "brief")
            self.assertIn("score non représentatif (couverture 10 %)", brf)
            self.assertNotIn(f"score {res.score['grade']} (", brf)
            cov_lines = [ln for ln in brf.splitlines() if ln.startswith("couverture :")]
            self.assertEqual(len(cov_lines), 1)
            self.assertIn(".swift", cov_lines[0])

            # markdown
            md = output.render(res, "md")
            self.assertIn("Score : non représentatif (couverture 10 %)", md)
            self.assertNotIn(f"**Score : {res.score['grade']} (", md)
            self.assertIn("Couverture : **10 %** (10/100 LOC de code)", md)

    def test_coverage_threshold_boundary(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "a.py").write_text(_make_lines(50, "x = 1"), encoding="utf-8")
            (root / "b.zig").write_text(_make_lines(50, "const x: i32 = 1;"), encoding="utf-8")
            res_eq = scan([td], ScanOptions())
            self.assertEqual(res_eq.coverage["ratio"], 0.5)
            self.assertTrue(res_eq.score["representative"])
            self.assertIn(f"score {res_eq.score['grade']} (", output.render(res_eq, "brief"))

            # Push just below 50%: 49.5% -> must be non-representative and display 49 % (not 50 %)
            (root / "b.zig").write_text(_make_lines(51, "const x: i32 = 1;"), encoding="utf-8")
            res_below = scan([td], ScanOptions())
            self.assertFalse(res_below.score["representative"])
            self.assertIn("score non représentatif (couverture 49 %)", output.render(res_below, "brief"))

    def test_zero_code_loc_and_unsupported_only(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "notes.md").write_text("# Hello\n", encoding="utf-8")
            res_empty = scan([td], ScanOptions())
            self.assertEqual(res_empty.coverage["supported_loc"], 0)
            self.assertEqual(res_empty.coverage["unsupported_loc"], 0)
            self.assertEqual(res_empty.coverage["ratio"], 1.0)
            self.assertTrue(res_empty.score["representative"])

            # Single unsupported file passed directly
            shader = root / "pass.wgsl"
            shader.write_text(_make_lines(20, "let v = 1u;"), encoding="utf-8")
            res_only = scan([str(shader)], ScanOptions())
            self.assertEqual(res_only.coverage["supported_loc"], 0)
            self.assertEqual(res_only.coverage["unsupported_loc"], 20)
            self.assertEqual(res_only.coverage["ratio"], 0.0)
            self.assertFalse(res_only.score["representative"])

    def test_adapts_automatically_to_detect_language(self) -> None:
        # Extensions in KNOWN_CODE_EXTS that detect_language supports (e.g. .rs) are never counted unsupported.
        self.assertIn(".rs", KNOWN_CODE_EXTS)
        lang_rs, _ = detect_language(Path("lib.rs"))
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "lib.rs").write_text("fn main() {\n    let x = 1;\n}\n", encoding="utf-8")
            res = scan([td], ScanOptions())
            if lang_rs is not None:
                self.assertEqual(res.coverage["unsupported_loc"], 0)
                self.assertEqual(res.coverage["supported_loc"], 3)
            else:
                self.assertEqual(res.coverage["unsupported_loc"], 3)
                self.assertIn(".rs", res.coverage["unsupported_by_ext"])

    def test_exclude_applies_to_unsupported_code(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "app.py").write_text(_make_lines(10, "x = 1"), encoding="utf-8")
            third = root / "third_party"
            third.mkdir()
            (third / "lib.lua").write_text(_make_lines(100, "local a = 1"), encoding="utf-8")

            res = scan([td], ScanOptions(exclude=["third_party"]))
            self.assertEqual(res.coverage["unsupported_loc"], 0)
            self.assertEqual(res.coverage["ratio"], 1.0)
            self.assertTrue(res.score["representative"])

    def test_cli_json_and_brief_with_unsupported_code(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "helper.py").write_text(_make_lines(5, "x = 1"), encoding="utf-8")
            (root / "main.kt").write_text(_make_lines(45, "val x = 1"), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(SCRIPTS / "greenscan.py"), td, "--format", "json"],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(proc.returncode, 0)
            data = json.loads(proc.stdout)
            self.assertEqual(data["coverage"]["supported_loc"], 5)
            self.assertEqual(data["coverage"]["unsupported_loc"], 45)
            self.assertFalse(data["score"]["representative"])


class GS611AssetPathFiltering(unittest.TestCase):
    def _heavy_png(self) -> bytes:
        return b"\x89PNG\r\n\x1a\n" + b"\x00" * 450_000

    def test_non_shipped_asset_directories_are_skipped(self) -> None:
        skipped_paths = [
            "docs/References/concept.png",
            "doc/architecture.png",
            "documentation/diagram.jpg",
            "reference/palette.png",
            "references/lighting.jpg",
            "design/landing.png",
            "mockups/v2/dashboard.png",
            "screenshots/home.png",
            "assets/modeles/animaux/source/apercu.jpg",
            "assets/src-assets/banner.png",
            "public/images/raw/photo.png",
        ]
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            payload = self._heavy_png()
            for rel in skipped_paths:
                fp = root / rel
                fp.parent.mkdir(parents=True, exist_ok=True)
                fp.write_bytes(payload)
            res = scan([td], ScanOptions(rules=["GS611"]))
            self.assertEqual(res.findings, [], f"Unexpected GS611 findings: {[f.file for f in res.findings]}")

    def test_shipped_assets_still_fire_gs611(self) -> None:
        shipped_paths = [
            "src/public/assets/hero.png",
            "static/img/background.jpg",
            "public/assets/source_logo.png",
        ]
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            payload = self._heavy_png()
            for rel in shipped_paths:
                fp = root / rel
                fp.parent.mkdir(parents=True, exist_ok=True)
                fp.write_bytes(payload)
            res = scan([td], ScanOptions(rules=["GS611"]))
            flagged = sorted(f.file for f in res.findings if f.rule == "GS611")
            self.assertEqual(flagged, sorted(shipped_paths))


if __name__ == "__main__":
    unittest.main()
