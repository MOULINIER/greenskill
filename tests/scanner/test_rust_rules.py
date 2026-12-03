"""Rust detector regressions through the scanner's file entry point."""
from __future__ import annotations

import textwrap
import unittest

from test_greenscan import ROOT, _scan_source
from greenscan.registry import rule_matrix


class RustRules(unittest.TestCase):
    def assert_finds(self, rule: str, bad: str, good: str) -> None:
        for source, expected in ((bad, True), (good, False)):
            with self.subTest(rule=rule, expected=expected):
                findings = _scan_source("survey.rs", textwrap.dedent(source), rules=[rule]).findings
                self.assertEqual([finding.rule for finding in findings], [rule] if expected else [])
                if findings:
                    self.assertTrue(findings[0].context.get("loop_line") or rule in ("GS201", "GS505"))

    def test_native_rust_dataset(self):
        for slug, line in (
            ("GS120-catalog-template", 14),
            ("GS121-session-csv", 5),
            ("GS122-calibration-lookup", 11),
            ("GS123-exclusive-tally", 6),
        ):
            case = ROOT / "dataset" / "cases" / "rust" / slug
            with self.subTest(case=slug):
                findings = _scan_source("bad.rs", (case / "bad.rs").read_text(encoding="utf-8")).findings
                self.assertEqual([(finding.rule, finding.line) for finding in findings], [(slug[:5], line)])
                self.assertFalse(_scan_source("good.rs", (case / "good.rs").read_text(encoding="utf-8")).findings)
        for slug in ("owned-catalog-label", "format-reads-export", "calibration-for-worker", "shared-tally"):
            trap = ROOT / "dataset" / "traps" / "rust" / slug / "code.rs"
            with self.subTest(trap=slug):
                self.assertFalse(_scan_source("code.rs", trap.read_text(encoding="utf-8")).findings)

    def test_copy_from_a_primitive_slice(self):
        self.assert_finds("GS120", """
            fn emit_frames<'a>(header: &'a [u8], frames: &[Frame]) {
                for frame in frames {
                    send(header.to_vec().as_slice(), frame);
                }
            }
        """, """
            fn emit_frames(header: &[Header], frames: &[Frame]) {
                for frame in frames {
                    send(header.to_vec().as_slice(), frame);
                }
            }
        """)

    def test_copy_ignores_shadowing_and_pointer_identity(self):
        cases = (
            "for template in templates { send(template.clone().as_str()); }",
            "for _ in templates { let template = read_template(); send(template.clone().as_str()); }",
            "for _ in templates { send_pointer(template.clone().as_str().as_ptr()); }",
            'for _ in templates { let deferred = || send(template.clone().as_str()); queue(deferred); }',
            'for _ in templates { emit(r#"send(template.clone().as_str())"#); /* template.clone().as_str() */ }',
        )
        for body in cases:
            with self.subTest(body=body):
                code = f"fn record(template: &String, templates: &[String]) {{ {body} }}"
                self.assertFalse(_scan_source("record.rs", code, rules=["GS120"]).findings)

    def test_string_buffer_and_custom_format_macro(self):
        bad = """
            fn export(temperatures: &[u64]) -> String {
                let mut out = String::new();
                for temp in temperatures {
                    out.push_str(&format!("{temp} C\\n"));
                }
                out
            }
        """
        custom = 'macro_rules! format { ($value:literal) => { "n/a" }; }\n'
        self.assert_finds("GS121", bad, custom + bad)
        self.assertFalse(_scan_source("export.rs", bad.replace("String::new()", "String::new().into_boxed_str()"),
                                      rules=["GS121"]).findings)

    def test_arc_requires_standard_type_and_borrow(self):
        bad = """
            use std::sync::{Arc, Mutex};
            fn run(cfg: &Arc<Config>, probes: &[Probe]) {
                for probe in probes {
                    read(cfg_arc::as_arc(cfg), probe);
                    read(Arc::clone(cfg).as_ref(), probe);
                }
            }
        """
        self.assert_finds("GS122", bad, bad.replace("std::sync", "crate::sync"))
        self.assert_finds("GS122", bad.replace("Arc::clone", "::std::sync::Arc::clone"),
                          bad.replace("Arc::clone", "crate::Arc::clone"))

    def test_mutex_local_requires_exclusive_access(self):
        self.assert_finds("GS123", """
            fn sum(readings: &[u32]) {
                let mut sum = std::sync::Mutex::new(0);
                for reading in readings {
                    *sum.lock().unwrap() += *reading;
                }
            }
        """, """
            fn sum(readings: &[u32]) {
                let sum = std::sync::Arc::new(std::sync::Mutex::new(0));
                for reading in readings {
                    *sum.lock().unwrap() += *reading;
                }
            }
        """)

    def test_legacy_concat_and_membership(self):
        concat = """
            fn listing(rows: &[String]) -> String {
                let mut out = String::new();
                for row in rows {
                    out = format!("{out}{row}");
                }
                out
            }
        """
        self.assert_finds("GS101", concat, concat.replace('format!("{out}{row}")', 'out + row'))
        membership = """
            fn matches(codes: &[u32], ids: &[u32]) -> usize {
                ids.iter().filter(|id| codes.contains(*id)).count()
            }
        """
        self.assert_finds("GS102", membership, membership.replace("&[u32], ids", "&std::collections::HashSet<u32>, ids"))

    def test_legacy_regex_capacity_and_io(self):
        self.assert_finds("GS103", r'''
            for row in rows { emit(regex::Regex::new(r"^\d+$")?.is_match(row)); }
        ''', r'''
            let re = regex::Regex::new(r"^\d+$")?;
            for row in rows { emit(re.is_match(row)); }
        ''')
        self.assert_finds("GS202", """
            let mut rows = Vec::new();
            for entry in source { rows.push(entry); }
        """, """
            let mut rows = Vec::with_capacity(source.len());
            for entry in source { rows.push(entry); }
        """)
        output = """
            let mut file = std::fs::File::create(path)?;
            for row in rows { writeln!(file, "{row}")?; }
        """
        self.assert_finds("GS302", output, output.replace(
            "std::fs::File::create(path)?", "std::io::BufWriter::new(std::fs::File::create(path)?)"))
        for macro in ("println", "print", "eprintln", "eprint"):
            self.assert_finds("GS304", f'for row in rows {{ {macro}!("{{row}}"); }}',
                              'for row in rows { writeln!(output, "{row}")?; }')

    def test_file_read_must_feed_lines(self):
        read = """
            fn summarize(path: &std::path::Path) -> std::io::Result<usize> {
                let contents = std::fs::read_to_string(path)?;
                Ok(contents.lines().count())
            }
        """
        self.assert_finds("GS201", read, read.replace("contents.lines().count()", 'contents.len() + "a\\nb".lines().count()'))
        self.assert_finds("GS201", read.replace("let contents = std::fs::read_to_string(path)?;",
                                              "").replace("contents.lines()", "std::fs::read_to_string(path)?.lines()"),
                          read.replace("contents.lines().count()", "contents.len()"))

    def test_rust_http_await_and_request_body(self):
        get = """
            async fn load(client: &reqwest::Client, urls: &[String]) -> reqwest::Result<()> {
                for url in urls {
                    client.get(url)
                        .send()
                        .await?;
                }
                Ok(())
            }
        """
        self.assert_finds("GS402", get, get.replace("client: &reqwest::Client", "client: &CustomClient"))
        self.assertFalse(_scan_source("load.rs", get, rules=["GS403"]).findings)
        post = """
            async fn publish(client: &reqwest::Client, samples: &[u64]) -> reqwest::Result<()> {
                for sample in samples {
                    client.post("https://example.test/measurements").json(sample).send().await?;
                }
                Ok(())
            }
        """
        self.assert_finds("GS408", post, post.replace("sample in samples", "sample in samples.chunks(32)"))
        self.assertFalse(_scan_source("publish.rs", post, rules=["GS403"]).findings)

    def test_sqlx_materializes_unbounded_sorted_rows(self):
        query = '''
            let rows = sqlx::query("SELECT id, title FROM books ORDER BY id").fetch_all(pool).await?;
        '''
        self.assert_finds("GS505", query, query.replace("ORDER BY id", "ORDER BY id LIMIT 50"))
        self.assertFalse(_scan_source("stream.rs", query.replace("fetch_all", "fetch"), rules=["GS505"]).findings)

    def test_rule_matrix_excludes_unsupported_rust_pairs(self):
        matrix = rule_matrix()
        self.assertNotIn("rust", matrix["GS511"])
        self.assertNotIn("rust", matrix["GS702"])
