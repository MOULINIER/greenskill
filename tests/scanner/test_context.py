"""Regression tests for contexts that can make performance patterns benign."""
import textwrap
import unittest

from test_greenscan import _scan_source


class DetectorContext(unittest.TestCase):
    def assert_rule(self, rule, source, expected, filename="example.py"):
        findings = _scan_source(filename, textwrap.dedent(source), rules=[rule]).findings
        self.assertEqual(bool(findings), expected, findings)

    def test_python_membership_collection_size(self):
        examples = (
            ("literal list", "", "[1, 2]", False),
            ("literal set", "", "{1, 2}", False),
            ("small constant", "ALLOWED = (1, 2)\n", "ALLOWED", False),
            ("small list", "allowed = [1, 2]\n", "allowed", False),
            ("reassigned list", "allowed = [1, 2]\nallowed = load_ids()\n", "allowed", True),
            ("mutated list", "allowed = [1, 2]\nallowed.extend(load_ids())\n", "allowed", True),
            ("starred list", "", "[1, *load_ids()]", True),
            ("large tuple", "", "(1, 2, 3, 4, 5, 6, 7, 8, 9)", True),
        )
        for label, setup, collection, expected in examples:
            with self.subTest(label=label):
                source = f"{setup}for row in rows:\n    if row in {collection}:\n        use(row)\n"
                self.assert_rule("GS102", source, expected)

    def test_python_loop_bounds_and_joins(self):
        examples = (
            ("small outer", "codes = (1, 2)\n", "codes", "rows", False),
            ("small inner", "codes = {1, 2}\n", "records", "codes", False),
            ("small descending range", "", "records", "range(10, -1, -2)", False),
            ("large descending range", "", "records", "range(100000, 0, -1)", True),
            ("dependent inner", "", "records", "left.children", False),
            ("independent dynamic inputs", "", "records", "rows", True),
        )
        for label, setup, outer, inner, expected in examples:
            with self.subTest(label=label):
                source = f"{setup}for left in {outer}:\n    for right in {inner}:\n        if left == right:\n            use(left)\n"
                self.assert_rule("GS105", source, expected)
        self.assert_rule("GS105", """
            for left in records:
                for right in rows:
                    def callback():
                        return left.id == right.id
        """, False)
        self.assert_rule("GS105", """
            for left in records:
                for right in rows:
                    if left.amount + right.amount == right.limit:
                        emit(left, right)
        """, False)

    def test_javascript_search_on_per_iteration_split(self):
        self.assert_rule("GS102", """
            for (const line of lines) {
                const tokens = line.split(",");
                if (tokens.includes(needle)) emit(line);
            }
        """, False, "example.js")
        self.assert_rule("GS102", """
            const tokens = header.split(",");
            for (const line of lines) {
                if (tokens.includes(line)) emit(line);
            }
        """, True, "example.js")
        self.assert_rule("GS102", """
            for (const batch of batches) {
                const tokens = batch.split(",");
                for (const line of lines) {
                    if (tokens.includes(line)) emit(line);
                }
            }
        """, True, "example.js")

    def test_csharp_database_query_is_not_an_in_memory_join(self):
        source = """
            class Data : DbContext {
                public COLLECTION<Item> Entries { get; set; }
                public void Seed(IEnumerable<Item> entries) {
                    foreach (var entry in entries) {
                        if (!Entries.Where(row => row.Id == entry.Id).Any()) Emit(entry);
                    }
                }
            }
        """
        self.assert_rule("GS105", source.replace("COLLECTION", "DbSet"), False, "Example.cs")
        self.assert_rule("GS105", source.replace("COLLECTION", "List"), True, "Example.cs")

    def test_python_cli_reporting_and_hot_logging(self):
        self.assert_rule("GS304", """
            if "__main__" == __name__:
                for row in results:
                    print(row)
        """, False)
        self.assert_rule("GS304", """
            def main():
                for row in results:
                    print(row)
            if __name__ == "__main__":
                raise SystemExit(main())
        """, False)
        self.assert_rule("GS304", """
            def report():
                for row in results:
                    print(row)
        """, True)
        self.assert_rule("GS304", """
            if __name__ == "__main__":
                while True:
                    print(read_event())
        """, True)
        self.assert_rule("GS304", """
            def main():
                for row in results:
                    logger.debug(f"Evaluated {row}")
            if __name__ == "__main__":
                main()
        """, True)

    def test_javascript_spread_with_fixed_or_computed_object_keys(self):
        source = """
            let style = {};
            for (const step of steps) {
                style = { ...style, KEY: step.value };
            }
        """
        self.assert_rule("GS114", source.replace("KEY", "color"), False, "example.ts")
        self.assert_rule("GS114", source.replace("KEY", "[step.key]"), True, "example.ts")
        self.assert_rule("GS114", source.replace("KEY", "color").replace("= {}", "= shared"), True, "example.ts")
        self.assert_rule("GS114", source.replace("KEY", "color").replace("for (", "populate(style);\n            for ("),
                         True, "example.ts")

    def test_java_connection_retained_by_constructor(self):
        source = """
            class Store {
                Connection connection;
                HEADER {
                    this.connection = DriverManager.getConnection(url);
                }
            }
        """
        self.assert_rule("GS507", source.replace("HEADER", "Store(String url)"), False, "Store.java")
        self.assert_rule("GS507", source.replace("HEADER", "void refresh(String url)"), True, "Store.java")

    def test_escape_key_listener_and_expensive_keyboard_handling(self):
        source = """
            function onKey(event) {
                if (event.key === "Escape") {
                    ACTION;
                }
            }
            document.addEventListener("keydown", onKey);
        """
        self.assert_rule("GS607", source.replace("ACTION", "closeDialog()"), False, "example.js")
        self.assert_rule("GS607", source.replace("ACTION", "fetch('/api')"), True, "example.js")
