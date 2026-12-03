"""Regression cases for native source discovery, lexical masking and detector context."""

import tempfile
import textwrap
import unittest
from pathlib import Path

from test_greenscan import _scan_source
from greenscan.lang import detect_language, discover
from greenscan.lexer import build_brace_index, mask


class NativeDiscovery(unittest.TestCase):
    def test_native_extensions(self):
        for extension, language in (
            (".c", "c"), (".rs", "rust"),
            *((suffix, "cpp") for suffix in
              (".cpp", ".cc", ".cxx", ".c++", ".hpp", ".hh", ".hxx", ".h++", ".ipp", ".inl", ".tpp", ".CPP")),
        ):
            with self.subTest(extension=extension):
                self.assertEqual(detect_language(Path("scene" + extension)), (language, "code"))

    def test_header_markers_in_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            header = Path(tmp) / "scene.h"
            c_header = '''/* namespace scene; class Camera; std::string */
                #define DOC "template<int> \\"
                const char *description = "render::Scene";
                #ifdef __cplusplus
                extern "C" {
                #endif
                struct Camera { int focus; };
                #ifdef __cplusplus
                }
                #endif
            '''
            header.write_text(textwrap.dedent(c_header), encoding="utf-8")
            self.assertEqual(detect_language(header), ("c", "code"))
            for code in ("namespace scene {}", "class Camera;", "template<int N> struct Camera;",
                         "using scene_handle = render::Scene;", "std::string describe();"):
                with self.subTest(code=code):
                    header.write_text(code, encoding="utf-8")
                    self.assertEqual(detect_language(header), ("cpp", "code"))

    def test_native_build_dirs_and_explicit_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("src", "CMakeFiles", "cmake-build-release", "_deps", "vendor", "third_party", "external"):
                (root / name).mkdir()
                (root / name / "example.cpp").touch()
            _, files = discover([tmp])
            self.assertEqual([f.rel for f in files], ["external/example.cpp", "src/example.cpp",
                                                     "third_party/example.cpp"])
            _, files = discover([str(root / "_deps" / "example.cpp")])
            self.assertEqual([f.rel for f in files], ["example.cpp"])


class NativeLexer(unittest.TestCase):
    def test_cpp_literals_and_continued_directives(self):
        source = textwrap.dedent(r"""
            #define STUFF(x) } \
                for (;;) { [ { \
                #x
            // comment continued \
            } ] ) not code
            auto width = 1'000'000 + 0xFE'ED;
            char separator = '\'';
            auto x = R"d{}[]({ } ] " quotes )d{}[]";
            auto y = u8R"tag(while (true) {})tag";
            auto z = LR"(// not a comment [)";
            auto a = uR"a({ not code)a";
            auto b = UR"b(} not code)b";
            void frame() {
                for (;;) { pump(); }
            }
        """)
        masked, literals = mask(source, "cpp")
        self.assertEqual(len(masked), len(source))
        self.assertEqual(masked.count("\n"), source.count("\n"))
        self.assertIn("1'000'000 + 0xFE'ED", masked)
        self.assertNotIn("not code", masked)
        self.assertEqual([lit.kind for lit in literals], ["char", "raw", "raw", "raw", "raw", "raw"])
        self.assertEqual(literals[1].value, '{ } ] " quotes ')
        idx = build_brace_index(source, "cpp")
        self.assertEqual([(r.kind, r.name) for r in idx.regions], [("func", "frame"), ("loop", "")])

    def test_cpp_regions(self):
        source = textwrap.dedent("""
            namespace game {
            enum class Phase { live };
            struct Frame {
                int id;
                Frame(int x) : first(x), second{make(x)} { finish(); }
                [[nodiscard]] int mesh() const noexcept(noexcept(draw())) override { return id; }
                int operator()(int i) const { return i; }
            };
            extern "C" { void run() { pump(); } }
            extern "C" int render(int i) { return i; }
            template<class T> auto Frame::draw(T& value) const noexcept -> int {
                for (const auto& item : values) { render(item); }
                for (auto& [key, value] : table) { inspect(key, value); }
                for (std::size_t i = 0; i < count; ++i) update(i);
                while (ready()) { work(); }
                do { settle(); } while (true);
                do tick(); while (ready());
                for (;;) { spin(); }
                std::for_each(values.begin(), values.end(), [&](auto& value) { draw(value); });
                std::ranges::transform(values, output.begin(), [this](const auto& x) { return mesh() + x; });
                auto deferred = [=] { return compute(); };
            }
            }
        """)
        idx = build_brace_index(source, "cpp")
        self.assertEqual([r.name for r in idx.iter_regions(("func",))],
                         ["Frame", "mesh", "operator()", "run", "render", "draw"])
        loops = list(idx.iter_regions(("loop",)))
        self.assertEqual([r.loop_vars for r in loops], [("item",), ("key", "value"), ("i",), (), (), (), ()])
        self.assertEqual([r.iterable for r in loops[:2]], ["values", "table"])
        self.assertEqual([r.infinite for r in loops], [False, False, False, False, True, False, True])
        self.assertEqual([(r.name, r.loop_vars) for r in idx.iter_regions(("iter",))],
                         [("for_each", ("value",)), ("transform", ("x",))])
        self.assertTrue(idx.function(source.index("return compute")).is_function)
        self.assertFalse(idx.loops(source.index("return compute")))
        self.assertEqual(idx.function(source.index("draw(value);")).name, "for_each")

    def test_rust_lifetimes_strings_and_regions(self):
        source = textwrap.dedent(r"""
            impl<'a> Survey<'a> {
                pub async fn process<'b>(&'b self, id: &'static str) -> &'a str {
                    /* outer /* nested */ } */
                    let values = vec![b'\x41', b'B'];
                    let json = r##" braces } quote "# before end "##;
                    let raw = br#"{tail "#;
                    let bytes = b"{}";
                    let text = format!("{id} {}", json);
                    let chars = ['\u{41}', 'é'];
                    let inspect = move |x| { touch(x); };
                    values.iter().for_each(|x| { emit(x); });
                    for (n, entry) in values.iter().enumerate() { touch(entry); }
                    'survey: loop {
                        while let Some(record) = next() { send(record).await; }
                        while ready() { finish(); }
                        break 'survey;
                    }
                    id
                }
            }
        """)
        masked, literals = mask(source, "rust")
        self.assertEqual(len(masked), len(source))
        for token in ("<'a>", "&'b self", "&'static str", "'survey:", "vec![", "format!("):
            self.assertIn(token, masked)
        self.assertEqual([lit.kind for lit in literals], ["char", "char", "raw", "raw", "str", "str", "char", "char"])
        idx = build_brace_index(source, "rust")
        self.assertEqual([r.kind for r in idx.root.children], ["class"])
        self.assertTrue(idx.in_async(source.index("send(record)")))
        self.assertEqual([r.loop_vars for r in idx.iter_regions(("loop",))],
                         [("n", "entry"), (), ("record",), ()])
        self.assertEqual([r.loop_vars for r in idx.iter_regions(("lambda",))], [("x",), ("x",)])
        self.assertTrue(idx.loops(source.index("emit(x)")))


class NativeDetectorContext(unittest.TestCase):
    def assert_rules(self, filename, source, expected):
        findings = _scan_source(filename, textwrap.dedent(source)).findings
        self.assertEqual([f.rule for f in findings], expected, findings)

    def test_native_db_apis_and_cursor(self):
        for api in ("sqlite3_prepare_v3(db, queries[i], -1, 0, &stmt, 0)", "PQexec(db, queries[i])",
                    "mysql_query(db, queries[i])"):
            with self.subTest(api=api):
                self.assert_rules("query.c", "void rows() { for (int i = 0; i < n; ++i) { " + api + "; } }",
                                  ["GS501"])
        self.assert_rules("query.cpp", """
            void rows(sqlite3_stmt* query) {
                for (int result = sqlite3_step(query); result == SQLITE_ROW; result = sqlite3_step(query)) {
                    emit(sqlite3_column_int(query, 0));
                }
            }
        """, [])

    def test_native_sleep_apis(self):
        for filename, fetch, wait in (
            ("http.c", "curl_easy_perform(client)", "usleep(25000)"),
            ("http.cpp", "cpr::Get(url)", "Sleep(25)"),
            ("http.cpp", "cpr::Get(url)", "std::this_thread::sleep_for(25ms)"),
        ):
            with self.subTest(wait=wait):
                self.assert_rules(filename, f"void monitor() {{ while (active()) {{ {fetch}; {wait}; }} }}",
                                  ["GS405"])

    def test_ranges_find_and_deferred_lambda(self):
        self.assert_rules("lookup.cpp", """
            void table_index(const std::vector<int>& records, const std::vector<int>& keys) {
                for (int key : keys) {
                    const auto found = std::ranges::find(records, key);
                    emit(found != records.end());
                }
            }
        """, ["GS102"])
        self.assert_rules("lookup.cpp", """
            void table_index(const std::vector<int>& records, const std::vector<int>& keys) {
                for (int key : keys) {
                    callbacks.push_back([&, key] {
                        const auto found = std::ranges::find(records, key);
                        emit(found != records.end());
                    });
                }
            }
        """, [])
        self.assert_rules("lookup.cpp", """
            void update(std::vector<int>& records, const std::vector<int>& keys) {
                for (int key : keys) {
                    if (std::ranges::find(records, key) == records.end()) records.push_back(key);
                }
            }
        """, [])

    def test_append_stream_and_distinct_paths(self):
        self.assert_rules("log.cpp", """
            void append(const std::vector<std::string>& logs, const std::string& path) {
                for (const auto& entry : logs) {
                    std::ofstream stream(path, std::ios::app);
                    stream << entry;
                }
            }
        """, ["GS301"])
        self.assert_rules("log.cpp", """
            void export_frames(const std::vector<std::string>& paths) {
                for (const auto& path : paths) {
                    std::ofstream stream(path);
                    stream << "frame";
                }
            }
        """, [])
