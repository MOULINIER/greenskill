"""C and C++ detector regressions through the scanner entry point."""

import textwrap
import unittest

from test_greenscan import _scan_source


class NativeCRules(unittest.TestCase):
    def findings(self, rule, source, filename="example.cpp"):
        scan = _scan_source(filename, textwrap.dedent(source))
        return [finding for finding in scan.findings if finding.rule == rule]

    def test_invariant_strlen_and_wcslen_bounds(self):
        examples = (
            ("example.c", "const char* text", "for (size_t i = 0; i < strlen(text); ++i) consume(text[i]);"),
            ("example.cpp", "wchar_t const *text",
             "size_t i = 0; while (i < std::wcslen(text)) { consume(text[i]); ++i; }"),
        )
        for filename, declaration, loop in examples:
            with self.subTest(filename=filename):
                matches = self.findings("GS104", f"void report({declaration}) {{\n{loop}\n}}", filename)
                self.assertEqual([(m.line, m.confidence) for m in matches], [(2, "medium")])

    def test_strlen_rejects_mutation_and_escaped_alias(self):
        for prefix, body in (
            ("", "advance(text);"),
            ("remember(text);", "emit(text[i]);"),
            ("", "emit(& text[i]);"),
        ):
            with self.subTest(prefix=prefix, body=body):
                self.assertFalse(self.findings("GS104", f"""
                    void report(const char* text) {{
                        {prefix}
                        for (size_t i = 0; i < strlen(text); ++i) {{ {body} }}
                    }}
                """, "example.c"))

    def test_realloc_requires_linear_growth_and_reused_pointer(self):
        source = """
            int* collect(size_t limit) {
                int* items = 0;
                for (size_t i = 0; i < limit; ++i) {
                    int* candidate = realloc(items, (i + 2U) * sizeof(*items));
                    if (!candidate) return items;
                    items = candidate;
                    items[i] = 4;
                }
                return items;
            }
        """
        self.assertEqual(len(self.findings("GS206", source, "example.c")), 1)
        for variant in (source.replace("(i + 2U)", "(i * 2U)"),
                        source.replace("items = candidate;", "consume(candidate);"),
                        source.replace("items[i] = 4;", "i = 0;")):
            self.assertFalse(self.findings("GS206", variant, "example.c"))

    def test_const_value_parameter_reads_only_stable_properties(self):
        source = """
            static size_t entryCount(int offset, std::map<int, std::string> const entries) {
                return entries.size() + offset;
            }
        """
        self.assertEqual(len(self.findings("GS117", source)), 1)
        for variant in (source.replace("const entries", "const& entries"),
                        source.replace("entries.size()", "std::move(entries).size()"),
                        source.replace("entries.size()", "entries.bucket_count()"),
                        "virtual " + source.lstrip()):
            self.assertFalse(self.findings("GS117", variant))
        self.assertFalse(self.findings("GS117", """
            void replace(std::vector<int> entries) {
                current = std::move(entries);
            }
        """))

    def test_range_value_requires_visible_expensive_element(self):
        source = """
            size_t length(const std::vector<std::vector<int>>& labels) {
                size_t result = 0;
                for (auto label : labels) result += label.size();
                return result;
            }
        """
        self.assertEqual(len(self.findings("GS118", source)), 1)
        for variant in (source.replace("auto label", "const auto& label"),
                        source.replace("std::vector<std::vector<int>>", "std::vector<int>"),
                        source.replace("const std::vector<std::vector<int>>&", "const Labels&"),
                        source.replace("result += label.size();", "{ label.clear(); result += label.size(); }"),
                        source.replace("label.size()", "label.capacity()")):
            self.assertFalse(self.findings("GS118", variant))

    def test_endl_reports_explicit_flush_on_repeated_output(self):
        source = """
            void exportLines(std::ofstream& out, const std::vector<int>& rows) {
                for (int row : rows) {
                    out << row
                        << std::endl;
                }
            }
        """
        self.assertEqual(len(self.findings("GS305", source)), 1)
        for variant in (source.replace("std::ofstream", "std::ostringstream"),
                        source.replace("std::endl", r"'\n'"),
                        source.replace("out << row", "std::cerr << row"),
                        source.replace("<< std::endl;", "<< std::endl; std::cin >> answer;")):
            self.assertFalse(self.findings("GS305", variant))

    def test_gpu_fence_only_after_same_fence_was_submitted(self):
        source = """
            void drawFrame() {
                check(f.vkQueueSubmit(queue, 1, &submitInfo, fence));
                check(f.vkWaitForFences(device, 1, &fence, VK_TRUE, UINT64_MAX));
            }
        """
        self.assertEqual(len(self.findings("GS705", source)), 1)
        for variant in (source.replace(", fence));", ", otherFence));"),
                        source.replace("UINT64_MAX", "0"),
                        source.replace("check(f.vkQueueSubmit(queue, 1, &submitInfo, fence));", ""),
                        source.replace("drawFrame()", "resizeSwapchain()")):
            self.assertFalse(self.findings("GS705", variant))
        self.assertFalse(self.findings("GS705", "void render() { if (resized) vkDeviceWaitIdle(device); }"))
        self.assertTrue(self.findings("GS705", "void render() { glFinish(); }", "example.c"))

    def test_atomic_poll_uses_existing_idle_rule(self):
        examples = (
            ("example.cpp", "std::atomic<bool>& ready", "!ready.load(std::memory_order_acquire)", "", "high"),
            ("example.cpp", "std::atomic<bool>& ready", "!ready.load()", "std::this_thread::sleep_for(850us);", "medium"),
            ("example.c", "atomic_bool ready", "!atomic_load(&ready)", "usleep(250);", "medium"),
        )
        for filename, declaration, condition, body, confidence in examples:
            with self.subTest(filename=filename, condition=condition, body=body):
                source = f"void wait({declaration}) {{ while ({condition}) {{ {body} }} }}"
                self.assertEqual([m.confidence for m in self.findings("GS701", source, filename)], [confidence])
        self.assertFalse(self.findings("GS701", "void wait(bool ready) { while (!ready) {} }"))
        self.assertFalse(self.findings("GS701",
                                       "void wait(std::atomic<bool>& flag) { while (!flag.load() && retries--) {} }"))

    def test_find_ignores_small_fixed_arrays_only(self):
        source = """
            namespace report {
            namespace {
            constexpr std::array keys{1, 2, 3, 4};
            }
            int match(const std::vector<int>& records) {
                for (int id : records) {
                    if (std::find(keys.cbegin(), keys.cend(), id) != keys.end()) return id;
                }
                return -1;
            }
            }
        """
        self.assertFalse(self.findings("GS102", source))
        self.assertTrue(self.findings("GS102", source.replace("1, 2, 3, 4", "1, 2, 3, 4, 5, 6, 7, 8, 9")))
        source = source.replace("1, 2, 3, 4", ', '.join(f'"{i},x"' for i in range(9)))
        self.assertTrue(self.findings("GS102", source))

    def test_c_strstr_search_still_reports(self):
        self.assertTrue(self.findings("GS102", """
            void match(const char *archive, char (*codes)[3], size_t n) {
                for (size_t i = 0; i < n; ++i) consume(strstr(archive, codes[i]));
            }
        """, "example.c"))

    def test_stream_copy_requires_evidence_of_line_by_line_replay(self):
        source = """
            void read(std::ifstream& input) {
                std::string file{std::istreambuf_iterator<char>(input), std::istreambuf_iterator<char>()};
                std::istringstream records(file);
                for (std::string line; std::getline(records, line);) consume(line);
            }
        """
        self.assertEqual([m.confidence for m in self.findings("GS201", source)], ["medium"])
        self.assertFalse(self.findings("GS201", source.replace("consume(line);", "consume(line, file);")))
        self.assertFalse(self.findings("GS201", source.replace("std::getline(records, line)", "parse(records, line)")))

    def test_vector_reserve_confidence_matches_bound(self):
        template = """
            std::vector<int> copies(const std::vector<int>& items, size_t count) {
                std::vector<int> out;
                LOOP
                return out;
            }
        """
        examples = (
            ("for (auto item : items) out.push_back(item);", ["medium"]),
            ("for (size_t i = 0; i < items.size(); ++i) out.push_back(items[i]);", ["medium"]),
            ("for (size_t i = 0; i < 128; ++i) out.push_back(i);", ["medium"]),
            ("for (size_t i = 0; i < count; ++i) out.push_back(i);", ["low"]),
            ("for (auto item : items) if (item > 0) out.push_back(item);", []),
            ("for (size_t i = 0; i < 128; ++i) { out.push_back(i); i += 2; }", []),
        )
        for loop, expected in examples:
            with self.subTest(loop=loop):
                self.assertEqual([m.confidence for m in self.findings("GS202", template.replace("LOOP", loop))],
                                 expected)


if __name__ == "__main__":
    unittest.main()
