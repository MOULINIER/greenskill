"""Exercise the examples for static rules through the scanner's file entry point."""
import tomllib
import unittest

from test_greenscan import ROOT, _scan_source

from greenscan.lang import EXT_LANG


SNIPPET_FILES = {lang: f"snippet{ext}" for ext, lang in reversed(tuple(EXT_LANG.items()))}
SNIPPET_FILES["dockerfile"] = "Dockerfile"

# Only the bad side is skipped. The good side must stay clean in every pair.
MISSING_BAD = {
    ("GS102", "java", 4): "A bare method reference gives no type for keys; it could already be a HashSet.",
    ("GS106", "sql", 9): "An ordered index can satisfy ORDER BY LIMIT 1; the snippet has no schema.",
    ("GS201", "go", 7): "The detector tracks read-then-split, but skips the separate io.Copy consumer.",
    ("GS201", "rust", 8): "The detector tracks read-to-string with lines(); the output writer's type is absent.",
    ("GS203", "java", 3): "The detector handles chained iteration and cannot yet follow the detached list.",
    ("GS302", "go", 4): "The writer declaration is missing; f could be a buffered writer.",
    ("GS302", "rust", 5): "The writer declaration is missing; file could be a BufWriter.",
    ("GS701", "php", 6): "The custom isReady() implementation could block or perform work.",
}


class KnowledgeBaseExamples(unittest.TestCase):
    def test_static_examples(self):
        used_skips = set()
        for path in sorted((ROOT / "kb" / "rules").glob("*.toml")):
            with path.open("rb") as stream:
                rule = tomllib.load(stream)
            if rule["detection"] != "static":
                continue
            rule_id = rule["id"]
            for number, example in enumerate(rule.get("examples", []), 1):
                language = example["language"]
                if language not in SNIPPET_FILES:
                    continue
                key = (rule_id, language, number)
                for side in ("bad", "good"):
                    with self.subTest(rule=rule_id, language=language, example=number, side=side):
                        findings = _scan_source(SNIPPET_FILES[language], example[side], rules=[rule_id]).findings
                        if side == "good":
                            self.assertFalse(findings)
                        elif key in MISSING_BAD:
                            used_skips.add(key)
                            self.assertFalse(findings, "Remove the skip for this now-detected example")
                            self.skipTest(MISSING_BAD[key])
                        else:
                            self.assertTrue(findings)
        self.assertEqual(MISSING_BAD.keys() - used_skips, set(), "Stale example skip entries")
