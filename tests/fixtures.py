RSS_OK = """<?xml version="1.0"?>
<rss version="2.0"><channel>
  <title>T</title><link>https://example.com/</link><description>D</description>
  <lastBuildDate>Mon, 30 Nov 2026 12:00:00 GMT</lastBuildDate>
  <item><title>A</title><link>https://example.com/a</link><guid isPermaLink="false">g1</guid>
    <pubDate>Mon, 30 Nov 2026 09:00:00 GMT</pubDate>
    <enclosure url="https://example.com/a.mp3" length="10" type="audio/mpeg"/></item>
  <item><title>B</title><link>https://example.com/b</link><guid isPermaLink="false">g2</guid>
    <pubDate>Sun, 29 Nov 2026 09:00:00 GMT</pubDate></item>
</channel></rss>
"""

ATOM_OK = """<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>T</title><id>urn:feed:1</id><updated>2026-11-30T12:00:00Z</updated>
  <link href="https://example.com/" rel="alternate"/>
  <link href="https://example.com/atom.xml" rel="self"/>
  <author><name>Lumiocraft</name></author>
  <entry><title>A</title><id>urn:entry:1</id>
    <link href="https://example.com/a" rel="alternate"/>
    <published>2026-11-30T09:00:00Z</published><updated>2026-11-30T09:00:00Z</updated></entry>
</feed>
"""
