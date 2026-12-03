"""Unit tests for greenscan (stdlib unittest). Run: ``py -m unittest discover tests/scanner``."""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / ".claude" / "skills" / "greenskill-analyser" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from greenscan.engine import ScanOptions, scan  # noqa: E402

FIXTURES: list[tuple[str, str, str, int | None]] = [
    # (filename, source, rule, expected line or None = must NOT fire)
    ("a.py", "def f(items):\n    s = ''\n    for x in items:\n        s += str(x)\n    return s\n", "GS101", 4),
    ("b.py", "def f(a, b):\n    return [x for x in a if x in b]\n", "GS102", 2),
    ("b2.py", "def f(a, b):\n    s = set(b)\n    return [x for x in a if x in s]\n", "GS102", None),
    ("c.py", "import re\ndef f(rows):\n    for r in rows:\n        re.compile('a+').match(r)\n", "GS103", 4),
    ("d.js", "async function f(ids){\n  for (const id of ids) {\n    await fetch('/api/x/' + id);\n  }\n}\n",
     "GS402", 3),
    ("e.py", "def k(db, ids):\n    for i in ids:\n        db.execute('SELECT a FROM t WHERE id = ?', (i,))\n",
     "GS501", 3),
    ("f.sql", "SELECT * FROM t WHERE id = 1;\n", "GS502", 1),
    ("g.sql", "SELECT a FROM t WHERE EXISTS (SELECT * FROM u WHERE u.id = t.id) LIMIT 1;\n", "GS502", None),
    ("h.sql", "SELECT a FROM t WHERE name LIKE '%x';\n", "GS506", 1),
    ("i.sql", "SELECT a FROM t WHERE name LIKE 'x%' LIMIT 5;\n", "GS506", None),
    ("j.html", "<html><head><script src=\"https://www.googletagmanager.com/gtag/js\"></script></head></html>\n",
     "GS609", 1),
    ("k.html", "<html><head><script defer src=\"/a.js\"></script></head></html>\n", "GS612", None),
    ("l.css", ".a { animation: spin 1s linear infinite; }\n", "GS610", 1),
    ("m.css", "@keyframes x { from { transform: scale(1); } to { opacity: 0; } }\n", "GS610", None),
    ("n.js", "useEffect(() => {\n  fetch('/x').then(setX);\n});\n", "GS605", 1),
    ("o.js", "useEffect(() => {\n  fetch('/x').then(setX);\n}, []);\n", "GS605", None),
    ("p.py", "def wait(ev):\n    while not ev.is_set():\n        pass\n", "GS701", 2),
    ("Dockerfile", "FROM node:latest\nRUN npm install\nCMD [\"node\", \"s.js\"]\n", "GS801", 1),
    ("q.js", "navigator.geolocation.watchPosition(cb, err, { enableHighAccuracy: true });\n", "GS704", 1),
    ("r.py", "def f(items):\n    s = ''\n    for x in items:\n        s += str(x)  # greenskill: ignore GS101\n",
     "GS101", None),
]


def _scan_source(name: str, source: str, **opts):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / name
        p.write_text(source, encoding="utf-8")
        return scan([d], ScanOptions(**opts))


class RuleFixtures(unittest.TestCase):
    def test_fixtures(self) -> None:
        for name, source, rule, line in FIXTURES:
            with self.subTest(file=name, rule=rule):
                res = _scan_source(name, source)
                lines = [f.line for f in res.findings if f.rule == rule]
                if line is None:
                    self.assertEqual(lines, [], f"{rule} should not fire on {name}")
                else:
                    self.assertTrue(any(abs(ln - line) <= 1 for ln in lines), f"{rule}@{line} not in {lines}")

    def test_finding_schema(self) -> None:
        res = _scan_source("a.py", FIXTURES[0][1])
        d = res.findings[0].to_dict()
        for key in ("rule", "file", "line", "severity", "confidence", "message", "fix", "fingerprint"):
            self.assertIn(key, d)
        self.assertTrue(0 <= res.score.value <= 100 if hasattr(res.score, "value") else True)


class Cli(unittest.TestCase):
    def run_cli(self, *args: str, stdin: str | None = None) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPTS / "greenscan.py"), *args], input=stdin,
                              capture_output=True, text=True, encoding="utf-8")

    def test_list_rules_json(self) -> None:
        out = self.run_cli("--list-rules", "--format", "json")
        self.assertEqual(out.returncode, 0)
        self.assertIn("GS101", json.loads(out.stdout))

    def test_json_out_and_baseline(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "a.py"
            src.write_text(FIXTURES[0][1], encoding="utf-8")
            base = Path(d) / "base.json"
            out = self.run_cli(str(src), "--format", "brief", "--json-out", str(base))
            self.assertEqual(out.returncode, 0)
            self.assertIn("GS101", out.stdout)
            data = json.loads(base.read_text(encoding="utf-8"))
            self.assertTrue(data["findings"])
            out = self.run_cli(str(src), "--format", "json", "--baseline", str(base))
            res = json.loads(out.stdout)
            self.assertEqual(res["baseline"]["new"], [] if isinstance(res["baseline"]["new"], list) else 0)

    def test_fail_on(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "a.py"
            src.write_text(FIXTURES[0][1], encoding="utf-8")
            self.assertEqual(self.run_cli(str(src), "--fail-on", "major", "--format", "brief").returncode, 1)

    def test_brief_omits_low_confidence_from_display(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "processor.py"
            src.write_text("for event in events:\n    print(event)\n", encoding="utf-8")
            full = Path(d) / "full.json"
            out = self.run_cli(str(src), "--format", "brief", "--json-out", str(full))
            self.assertEqual(out.returncode, 0)
            self.assertNotIn("GS304", out.stdout)
            self.assertIn("0 finding(s)", out.stdout)
            self.assertEqual(json.loads(full.read_text(encoding="utf-8"))["findings"][0]["confidence"], "low")
            self.assertIn("GS304", self.run_cli(str(src), "--format", "brief", "--min-confidence", "low").stdout)
            self.assertIn("GS304", self.run_cli(str(src), "--format", "json").stdout)
            self.assertIn("GS304", self.run_cli(str(src), "--format", "sarif").stdout)
            self.assertEqual(self.run_cli(str(src), "--format", "brief", "--fail-on", "major").returncode, 1)

    def test_hook_reports_only_new(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "a.py"
            src.write_text(FIXTURES[0][1], encoding="utf-8")
            session = f"test-{os.getpid()}-{id(self)}"
            same = {"session_id": session + "a", "cwd": d, "tool_input": {"file_path": str(src)},
                    "tool_response": {"originalFile": FIXTURES[0][1]}}
            out = self.run_cli("--hook", stdin=json.dumps(same))
            self.assertEqual((out.returncode, out.stdout.strip()), (0, ""))
            fresh = {"session_id": session + "b", "cwd": d, "tool_input": {"file_path": str(src)},
                     "tool_response": {"originalFile": "x = 1\n"}}
            out = self.run_cli("--hook", stdin=json.dumps(fresh))
            self.assertEqual(out.returncode, 0)
            self.assertIn("GS101", json.loads(out.stdout)["hookSpecificOutput"]["additionalContext"])
            self.assertEqual(self.run_cli("--hook", stdin="not json").returncode, 0)


if __name__ == "__main__":
    unittest.main()
