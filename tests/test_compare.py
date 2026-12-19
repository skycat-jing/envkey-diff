import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from envkey_diff.cli import main
from envkey_diff.compare import compare_env_files
from envkey_diff.dotenv import parse_env_text
from envkey_diff.fingerprint import fingerprint, is_probably_secret_key, mask


def env(text, path):
    return parse_env_text(text, path=path)


class CompareTests(unittest.TestCase):
    def test_key_sets(self):
        left = env("A=1\nB=2\n", ".env.example")
        right = env("A=1\nC=3\n", ".env")
        result = compare_env_files(left, right)
        self.assertEqual(result.only_left, ["B"])
        self.assertEqual(result.only_right, ["C"])
        self.assertEqual(result.same_keys, ["A"])

    def test_changed_value_reported_without_value(self):
        left = env("API_TOKEN=aaaa1111\n", "left")
        right = env("API_TOKEN=bbbb2222\n", "right")
        result = compare_env_files(left, right)
        self.assertEqual(len(result.changed), 1)
        change = result.changed[0]
        self.assertTrue(change.secret)
        rendered = "\n".join(result.render())
        self.assertNotIn("aaaa1111", rendered)
        self.assertNotIn("bbbb2222", rendered)
        self.assertIn("API_TOKEN", rendered)

    def test_keys_only_mode_ignores_values(self):
        left = env("A=1\n", "left")
        right = env("A=2\n", "right")
        result = compare_env_files(left, right, compare_values=False)
        self.assertTrue(result.clean)

    def test_duplicate_and_bad_lines_reported(self):
        left = env("A=1\nA=2\nbroken\n", "left")
        right = env("A=1\n", "right")
        result = compare_env_files(left, right)
        rendered = "\n".join(result.render())
        self.assertIn("defined more than once", rendered)
        self.assertIn("line 3 is not a key assignment", rendered)

    def test_clean_result(self):
        left = env("A=1\n", "left")
        right = env("A=1\n", "right")
        self.assertTrue(compare_env_files(left, right).clean)


class FingerprintTests(unittest.TestCase):
    def test_fingerprint_is_stable_and_short(self):
        self.assertEqual(fingerprint("secret"), fingerprint("secret"))
        self.assertEqual(len(fingerprint("secret")), 8)
        self.assertNotEqual(fingerprint("secret"), fingerprint("secreu"))

    def test_mask_never_returns_value(self):
        self.assertEqual(mask(""), "(empty)")
        self.assertEqual(mask("changeme"), "changeme")
        self.assertEqual(mask("hunter2hunter2"), "<14 chars>")

    def test_secret_key_detection(self):
        self.assertTrue(is_probably_secret_key("STRIPE_SECRET_KEY"))
        self.assertTrue(is_probably_secret_key("db_password"))
        self.assertFalse(is_probably_secret_key("LOG_LEVEL"))


class CliTests(unittest.TestCase):
    def _run(self, left_text, right_text, extra=()):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch("envkey_diff.cli.read_env_file", side_effect=[
            env(left_text, "left"),
            env(right_text, "right"),
        ]):
            with redirect_stdout(out), redirect_stderr(err):
                code = main(["left", "right", *extra])
        return code, out.getvalue(), err.getvalue()

    def test_exit_zero_without_strict(self):
        code, out, _ = self._run("A=1\n", "B=2\n")
        self.assertEqual(code, 0)
        self.assertIn("B: only in right", out)

    def test_strict_exits_one_on_drift(self):
        code, _, _ = self._run("A=1\n", "B=2\n", ["--strict"])
        self.assertEqual(code, 1)

    def test_strict_clean_exits_zero(self):
        code, _, _ = self._run("A=1\n", "A=1\n", ["--strict"])
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
