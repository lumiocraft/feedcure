import io
import json
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

from feedcure import cli
from tests.fixtures import ATOM_OK, RSS_OK

BROKEN = """<rss version="2.0"><channel><title>t</title><link>https://e.com/</link><description>d</description>
<item><title>a</title><link>/a</link><pubDate>not a date</pubDate></item></channel></rss>"""


class CliTests(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        self.good = self.write("good.xml", RSS_OK)
        self.broken = self.write("broken.xml", BROKEN)

    def write(self, name, text):
        path = os.path.join(self.root, name)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path

    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_good_file_exits_zero(self):
        code, out, _ = self.run_cli([self.good])
        self.assertEqual(code, 0)
        self.assertIn("0 errors", out)

    def test_check_exits_one_on_error(self):
        code, _, _ = self.run_cli([self.broken, "--check"])
        self.assertEqual(code, 1)

    def test_errors_without_check_exit_zero(self):
        code, _, _ = self.run_cli([self.broken])
        self.assertEqual(code, 0)

    def test_json_shape(self):
        code, out, _ = self.run_cli([self.broken, "--json"])
        payload = json.loads(out)
        self.assertEqual(payload["summary"]["feeds"], 1)
        self.assertGreaterEqual(payload["summary"]["errors"], 1)
        self.assertEqual(payload["feeds"][0]["kind"], "rss")

    def test_missing_local_file_is_reported_not_a_traceback(self):
        code, out, _ = self.run_cli([os.path.join(self.root, "nope.xml")])
        self.assertEqual(code, 2)
        self.assertIn("not a local file and not a URL", out)

    def test_not_xml_exits_two(self):
        path = self.write("html.xml", "<html><body>hi</body>")
        code, out, _ = self.run_cli([path])
        self.assertEqual(code, 2)
        self.assertIn("not-xml", out)

    def test_no_fetch_blocks_remote(self):
        code, out, _ = self.run_cli(["https://example.com/feed.xml", "--no-fetch"])
        self.assertEqual(code, 2)
        self.assertIn("no-fetch", out)

    def test_quiet_hides_clean_feeds(self):
        code, out, _ = self.run_cli([self.good, "--quiet"])
        self.assertEqual(code, 0)
        self.assertNotIn("ok", out)

    def test_atom_example_is_clean(self):
        code, out, _ = self.run_cli([os.path.join("examples", "atom-good.xml")])
        self.assertEqual(code, 0)
        self.assertIn("0 errors", out)

    def test_version_exits_zero(self):
        with self.assertRaises(SystemExit) as caught:
            self.run_cli(["--version"])
        self.assertEqual(caught.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
