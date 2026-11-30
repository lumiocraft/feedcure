import unittest

from feeddoctor import parse


RSS = """<?xml version="1.0"?>
<rss version="2.0"><channel>
  <title>T</title><link>https://example.com/</link><description>D</description>
  <item><title>A</title><link>https://example.com/a</link><guid isPermaLink="false">g1</guid>
    <pubDate>Mon, 30 Nov 2026 09:00:00 GMT</pubDate>
    <enclosure url="https://example.com/a.mp3" length="10" type="audio/mpeg"/></item>
</channel></rss>
"""

ATOM = """<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>T</title><updated>2026-11-30T12:00:00Z</updated>
  <link href="https://example.com/" rel="alternate"/><link href="https://example.com/atom.xml" rel="self"/>
  <entry><title>A</title><id>urn:1</id><published>2026-11-30T09:00:00Z</published>
    <link href="https://example.com/a" rel="alternate"/></entry>
</feed>
"""

RDF = """<?xml version="1.0"?>
<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"
         xmlns="http://purl.org/rss/1.0/" xmlns:dc="http://purl.org/dc/elements/1.1/">
  <channel><title>T</title><link>https://example.com/</link><description>D</description></channel>
  <item><title>A</title><link>https://example.com/a</link><dc:date>2026-11-30T09:00:00Z</dc:date></item>
</rdf:RDF>
"""


class ParseTests(unittest.TestCase):
    def test_rss(self):
        feed = parse.load(RSS)
        self.assertEqual(feed.kind, "rss")
        self.assertEqual(feed.title, "T")
        self.assertEqual(len(feed.entries), 1)
        self.assertEqual(feed.entries[0].guid, "g1")
        self.assertEqual(feed.entries[0].enclosures[0].length, "10")
        self.assertEqual(feed.entries[0].date.year, 2026)

    def test_guid_used_as_link_when_permalink(self):
        feed = parse.load(RSS.replace('isPermaLink="false"', "").replace("<link>https://example.com/a</link>", ""))
        self.assertEqual(feed.entries[0].link, "g1")

    def test_atom(self):
        feed = parse.load(ATOM)
        self.assertEqual(feed.kind, "atom")
        self.assertEqual(feed.self_link, "https://example.com/atom.xml")
        self.assertEqual(feed.link, "https://example.com/")
        self.assertTrue(feed.has_author is False)
        self.assertEqual(feed.entries[0].guid, "urn:1")

    def test_rdf(self):
        feed = parse.load(RDF)
        self.assertEqual(feed.kind, "rdf")
        self.assertEqual(len(feed.entries), 1)

    def test_not_xml(self):
        with self.assertRaises(parse.ParseError):
            parse.load("<html><body>hi</body></html")

    def test_unknown_root(self):
        feed = parse.load("<html><body>hi</body></html>")
        self.assertEqual(feed.kind, "html")

    def test_rfc822_dates(self):
        self.assertIsNotNone(parse.parse_rfc822("Mon, 30 Nov 2026 09:00:00 GMT"))
        self.assertIsNone(parse.parse_rfc822("2026-11-30 09:00:00"))

    def test_rfc3339_dates(self):
        self.assertIsNotNone(parse.parse_rfc3339("2026-11-30T09:00:00Z"))
        self.assertIsNotNone(parse.parse_rfc3339("2026-11-30T09:00:00+02:00"))
        self.assertIsNone(parse.parse_rfc3339("30 Nov 2026"))


if __name__ == "__main__":
    unittest.main()
