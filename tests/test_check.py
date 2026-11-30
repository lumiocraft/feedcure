import unittest

from feeddoctor import check, parse
from tests.fixtures import ATOM_OK, RSS_OK


class CheckTests(unittest.TestCase):
    def codes(self, xml):
        report = check.check_feed(parse.load(xml), "test")
        return sorted(issue.code for issue in report.issues)

    def test_good_rss_is_clean(self):
        self.assertEqual(self.codes(RSS_OK), [])

    def test_good_atom_is_clean(self):
        self.assertEqual(self.codes(ATOM_OK), [])

    def test_missing_title_and_link(self):
        xml = "<rss version='2.0'><channel><description>d</description></channel></rss>"
        self.assertEqual(self.codes(xml), ["empty-feed", "missing-feed-link", "missing-feed-title"])

    def test_missing_description(self):
        xml = "<rss version='2.0'><channel><title>t</title><link>https://e.com/</link></channel></rss>"
        self.assertIn("missing-feed-description", self.codes(xml))

    def test_duplicate_ids(self):
        xml = """<rss version="2.0"><channel><title>t</title><link>https://e.com/</link><description>d</description>
        <item><title>a</title><guid>same</guid><pubDate>Mon, 30 Nov 2026 09:00:00 GMT</pubDate></item>
        <item><title>b</title><guid>same</guid><pubDate>Sun, 29 Nov 2026 09:00:00 GMT</pubDate></item>
        </channel></rss>"""
        self.assertIn("duplicate-id", self.codes(xml))

    def test_bad_date(self):
        xml = """<rss version="2.0"><channel><title>t</title><link>https://e.com/</link><description>d</description>
        <item><title>a</title><link>https://e.com/a</link><pubDate>2026-11-30 09:00:00</pubDate></item>
        </channel></rss>"""
        self.assertIn("bad-date", self.codes(xml))

    def test_relative_entry_link(self):
        xml = """<rss version="2.0"><channel><title>t</title><link>https://e.com/</link><description>d</description>
        <item><title>a</title><link>/a</link><pubDate>Mon, 30 Nov 2026 09:00:00 GMT</pubDate></item>
        </channel></rss>"""
        self.assertIn("bad-entry-link", self.codes(xml))

    def test_out_of_order(self):
        xml = """<rss version="2.0"><channel><title>t</title><link>https://e.com/</link><description>d</description>
        <item><title>old</title><link>https://e.com/1</link><pubDate>Sun, 29 Nov 2026 09:00:00 GMT</pubDate></item>
        <item><title>new</title><link>https://e.com/2</link><pubDate>Mon, 30 Nov 2026 09:00:00 GMT</pubDate></item>
        </channel></rss>"""
        self.assertIn("out-of-order", self.codes(xml))

    def test_enclosure_problems(self):
        xml = """<rss version="2.0"><channel><title>t</title><link>https://e.com/</link><description>d</description>
        <item><title>a</title><link>https://e.com/a</link><pubDate>Mon, 30 Nov 2026 09:00:00 GMT</pubDate>
        <enclosure url="/a.mp3" length="1.2 MB"/></item>
        </channel></rss>"""
        codes = self.codes(xml)
        self.assertEqual(codes.count("bad-enclosure"), 3)

    def test_atom_needs_self_link_and_updated(self):
        xml = """<feed xmlns="http://www.w3.org/2005/Atom"><title>t</title>
        <entry><title>a</title><id>urn:1</id><link href="https://e.com/a"/></entry></feed>"""
        codes = self.codes(xml)
        self.assertIn("missing-self-link", codes)
        self.assertIn("missing-feed-updated", codes)
        self.assertIn("missing-entry-date", codes)

    def test_atom_entry_without_id(self):
        xml = """<feed xmlns="http://www.w3.org/2005/Atom"><title>t</title><updated>2026-11-30T12:00:00Z</updated>
        <link href="https://e.com/atom.xml" rel="self"/><author><name>a</name></author>
        <entry><title>a</title><link href="https://e.com/a"/><updated>2026-11-30T09:00:00Z</updated></entry></feed>"""
        self.assertIn("missing-entry-id", self.codes(xml))

    def test_not_a_feed(self):
        self.assertEqual(self.codes("<html><body>hi</body></html>"), ["not-a-feed"])


if __name__ == "__main__":
    unittest.main()
