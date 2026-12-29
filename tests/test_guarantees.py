"""Run the distributed guarantees.py against throwaway repositories."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "units/phase-guarantee/.claude/scripts/guarantees.py"
ENV = {
    **os.environ,
    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull,
    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
}
PY_TESTS = """import app

# Guarantee: Totals include tax.
@case(1)
def test_total(
    rate,
):
    assert app.total(100) == 110


# Guarantee: Empty orders are refused.
# Guarantee: A refused order is not saved.
def test_empty():
    assert app.save([]) is None
"""
GO_TESTS = """package app

// Guarantee: IDs are unique.
func TestID(t *testing.T) {
	// Guarantee: IDs survive a | restart.
	t.Run("restart", func(t *testing.T) { check(t) })
}
"""


class GuaranteesTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init", "-q", "-b", "main")
        self.write("test_app.py", PY_TESTS)
        self.write("app_test.go", GO_TESTS)
        self.write("README.md", "# Guarantee: a sample in a document\n")
        self.git("add", ".")
        self.git("commit", "-qm", "base")
        self.git("switch", "-qc", "work")

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.root), *args], env=ENV, check=True, capture_output=True)

    def write(self, name, text):
        (self.root / name).write_text(text)

    def edit(self, name, old, new):
        text = (self.root / name).read_text()
        self.assertIn(old, text)
        self.write(name, text.replace(old, new))

    def run_script(self, *args, stdin=""):
        done = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.root, env=ENV, input=stdin,
                              capture_output=True, text=True)
        return done.returncode, done.stdout + done.stderr

    def test_list_names_the_test_behind_each_guarantee(self):
        code, out = self.run_script("list")
        self.assertEqual(code, 0)
        self.assertIn("| Totals include tax. | `test_total` |", out)
        self.assertIn("| Empty orders are refused. | `test_empty` |", out)
        self.assertIn("| A refused order is not saved. | `test_empty` |", out)
        self.assertIn("| IDs are unique. | `TestID` |", out)
        self.assertIn("| IDs survive a \\| restart. | `restart` |", out)
        self.assertNotIn("a sample in a document", out)

    def test_list_names_parameterized_and_escaped_js_tests(self):
        self.write("app.test.ts", """// Guarantee: Every route is served.
it.each(ROUTES)("serves %s", (route) => {});

// Guarantee: Every row is served.
it.each([["a", 1], ["b", f(2)]])('serves row %s', (row) => {});

// Guarantee: A missing address is unknown.
it("treats it as \\"unknown\\" without throwing", () => {});
""")
        code, out = self.run_script("list")
        self.assertEqual(code, 0)
        self.assertIn("| Every route is served. | `serves %s` |", out)
        self.assertIn("| Every row is served. | `serves row %s` |", out)
        self.assertIn('| A missing address is unknown. | `treats it as "unknown" without throwing` |', out)

    def test_list_names_csharp_tests(self):
        self.write("AppTests.cs", """public class AppTests
{
    // Guarantee: Zero is free.
    [Fact]
    public void Tax_Zero_ReturnsZero()
    {
    }

    // Guarantee: Tax is truncated.
    [Theory]
    [InlineData(19, 1)]
    public async Task Tax_Truncates(decimal subTotal, decimal expected)
    {
    }
}
""")
        code, out = self.run_script("list")
        self.assertEqual(code, 0)
        self.assertIn("| Zero is free. | `Tax_Zero_ReturnsZero` |", out)
        self.assertIn("| Tax is truncated. | `Tax_Truncates` |", out)

    def test_check_fails_until_the_list_is_written(self):
        self.assertEqual(self.run_script("list", "--check")[0], 1)
        self.run_script("list", "--write")
        self.assertEqual(self.run_script("list", "--check")[0], 0)
        self.edit("test_app.py", "Totals include tax.", "Totals exclude tax.")
        self.assertEqual(self.run_script("list", "--check")[0], 1)

    def test_changed_reports_an_edited_expectation(self):
        self.edit("test_app.py", "== 110", "== 100")
        code, out = self.run_script("changed", "main")
        self.assertEqual(code, 1)
        self.assertIn("test changed: test_app.py test_total\n  Totals include tax.", out)
        self.assertNotIn("Empty orders", out)

    def test_changed_reports_wrapped_arguments(self):
        self.edit("test_app.py", "    rate,\n", "    rate=0,\n")
        self.assertIn("Totals include tax.", self.run_script("changed", "main")[1])

    def test_changed_reports_a_removed_comment(self):
        self.edit("app_test.go", "// Guarantee: IDs are unique.\n", "")
        code, out = self.run_script("changed", "main")
        self.assertEqual(code, 1)
        self.assertIn("guarantee gone or reworded: app_test.go TestID\n  IDs are unique.", out)

    def test_changed_reports_a_deleted_file(self):
        (self.root / "app_test.go").unlink()
        self.assertIn("IDs are unique.", self.run_script("changed", "main")[1])

    def test_changed_reports_a_skip_added_above_the_comment(self):
        for first in ("# Guarantee: Totals include tax.", "# Guarantee: Empty orders are refused."):
            self.write("test_app.py", PY_TESTS.replace(first, f"@skip\n{first}"))
            self.assertIn(first.split(": ")[1], self.run_script("changed", "main")[1])

    def test_changed_ignores_moves_and_additions(self):
        self.git("mv", "test_app.py", "test_moved.py")
        self.write("test_new.py", "# Guarantee: New one.\ndef test_new():\n    pass\n")
        code, out = self.run_script("changed", "main")
        self.assertEqual((code, out), (0, ""))

    def test_changed_leaves_out_what_is_accounted_for(self):
        self.edit("test_app.py", "== 110", "== 100")
        self.edit("app_test.go", "// Guarantee: IDs are unique.\n", "")
        change = "- 変える保証:\n  - `Totals include tax.` → `Totals exclude tax.`\n"
        retire = "- 廃止する保証:\n  - `IDs are unique.`\n"
        code, out = self.run_script("changed", "--approved", "main", stdin=change)
        self.assertEqual(code, 1)
        self.assertNotIn("Totals include tax.", out)
        self.assertIn("IDs are unique.", out)
        self.assertEqual(self.run_script("changed", "--approved", "main", stdin=change + retire), (0, ""))

    def test_touched_only_needs_a_reason_and_a_guarantee_that_is_still_there(self):
        self.edit("test_app.py", "    rate,\n", "    rate=0,\n")
        said = "- 触れただけの保証:\n  - `Totals include tax.`{}\n"
        self.assertEqual(self.run_script("changed", "--approved", "main", stdin=said.format(""))[0], 1)
        reason = said.format("：引数に既定値を足した")
        self.assertEqual(self.run_script("changed", "--approved", "main", stdin=reason)[0], 0)
        self.edit("test_app.py", "# Guarantee: Totals include tax.\n", "")
        self.assertEqual(self.run_script("changed", "--approved", "main", stdin=reason)[0], 1)

    def test_match(self):
        section = "\n".join([
            "### 保証",
            "- 新たに宣言する保証:",
            "  - `New one.`",
            "    - 新しい約束",
            "- 変える保証:",
            "  - `Totals include tax.` → `Totals exclude tax.`",
            "- 廃止する保証:",
            "  - `IDs are unique.`",
        ])
        code, out = self.run_script("match", stdin=section)
        self.assertEqual(code, 1)
        for line in ("no such comment: New one.", "no such comment: Totals exclude tax.",
                     "still present: Totals include tax.", "still present: IDs are unique."):
            self.assertIn(line, out)
        self.write("test_new.py", "# Guarantee: New one.\ndef test_new():\n    pass\n")
        self.edit("test_app.py", "include tax", "exclude tax")
        self.edit("app_test.go", "// Guarantee: IDs are unique.\n", "")
        self.assertEqual(self.run_script("match", stdin=section)[0], 0)

    def test_match_reads_only_the_guarantees(self):
        section = "\n".join([
            "- 新たに宣言する保証:",
            "  - `IDs are unique.`",
            "    - `ID` は重ならない",
            "",
            "詳細を書く。",
            "- `app.py` に関数を足す",
            "  - `helper` を使う",
        ])
        self.assertEqual(self.run_script("match", stdin=section)[0], 0)

    def test_match_reports_a_guarantee_it_cannot_compare(self):
        section = "- 新たに宣言する保証:\n  - `IDs are unique.`\n  - Orders are kept."
        code, out = self.run_script("match", stdin=section)
        self.assertEqual(code, 1)
        self.assertIn("cannot be compared: Orders are kept.", out)

    def test_match_accepts_none_but_not_a_missing_section(self):
        self.assertEqual(self.run_script("match", stdin="保証: なし（文書だけの変更）")[0], 0)
        self.assertEqual(self.run_script("match", stdin="## 内容\nfoo")[0], 1)

    def test_an_unknown_base_is_an_error_not_a_pass(self):
        self.assertEqual(self.run_script("changed", "no-such-branch")[0], 2)


if __name__ == "__main__":
    unittest.main()
