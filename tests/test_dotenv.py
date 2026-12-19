import unittest

from envkey_diff.dotenv import parse_env_text


class ParseTests(unittest.TestCase):
    def test_simple_pairs(self):
        env = parse_env_text("A=1\nB=two\n")
        self.assertEqual(env.keys, ["A", "B"])
        self.assertEqual(env.entries["B"].value, "two")

    def test_export_prefix_is_kept_as_flag(self):
        env = parse_env_text("export TOKEN=abc\n")
        self.assertTrue(env.entries["TOKEN"].exported)
        self.assertEqual(env.entries["TOKEN"].value, "abc")

    def test_quoted_values_keep_spaces(self):
        env = parse_env_text('GREETING="hello world"\n')
        self.assertEqual(env.entries["GREETING"].value, "hello world")
        self.assertEqual(env.entries["GREETING"].quoted, '"')

    def test_single_quotes_are_literal(self):
        env = parse_env_text("PATHLIKE='a\\nb'\n")
        self.assertEqual(env.entries["PATHLIKE"].value, "a\\nb")

    def test_inline_comment_is_stripped_when_unquoted(self):
        env = parse_env_text("PORT=8080 # default\n")
        self.assertEqual(env.entries["PORT"].value, "8080")

    def test_comment_and_blank_lines_ignored(self):
        env = parse_env_text("\n# hi\n\nA=1\n")
        self.assertEqual(env.keys, ["A"])
        self.assertEqual(env.skipped, [])

    def test_bad_line_recorded_with_number(self):
        env = parse_env_text("A=1\nnot an assignment\n")
        self.assertEqual(env.skipped, [2])

    def test_duplicate_last_wins(self):
        env = parse_env_text("A=1\nA=2\n")
        self.assertEqual(env.entries["A"].value, "2")
        self.assertEqual(env.duplicates, ["A"])
        self.assertEqual(env.entries["A"].line_no, 2)

    def test_empty_value_allowed(self):
        env = parse_env_text("EMPTY=\n")
        self.assertEqual(env.entries["EMPTY"].value, "")


if __name__ == "__main__":
    unittest.main()
