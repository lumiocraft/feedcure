"""Checks for RSS 2.0, RSS 1.0 and Atom feeds."""

import re
from dataclasses import dataclass

ABSOLUTE_RE = re.compile(r"^https?://", re.IGNORECASE)
LENGTH_RE = re.compile(r"^[0-9]+$")


@dataclass
class Issue:
    code: str
    level: str
    message: str
    where: str = ""

    def as_dict(self):
        return {"code": self.code, "level": self.level, "message": self.message, "where": self.where}


class Report:
    def __init__(self, source):
        self.source = source
        self.kind = ""
        self.entries = 0
        self.issues = []

    def add(self, code, level, message, where=""):
        self.issues.append(Issue(code, level, message, where))

    @property
    def errors(self):
        return [issue for issue in self.issues if issue.level == "error"]

    @property
    def warnings(self):
        return [issue for issue in self.issues if issue.level == "warning"]

    def as_dict(self):
        return {
            "source": self.source,
            "kind": self.kind,
            "entries": self.entries,
            "errors": len(self.errors),
            "warnings": len(self.warnings),
            "issues": [issue.as_dict() for issue in self.issues],
        }


def _check_link(report, link, where, code):
    if not link:
        return
    if not ABSOLUTE_RE.match(link):
        report.add(code, "error", "link is not an absolute http(s) URL: %r" % link, where)


def check_feed(feed, source="feed"):
    """Check a parsed feed and return a Report."""
    report = Report(source)
    report.kind = feed.kind
    report.entries = len(feed.entries)

    if feed.kind not in ("rss", "rdf", "atom"):
        report.add("not-a-feed", "error", "root element is <%s>, not <rss>, <rdf:RDF> or <feed>" % feed.kind)
        return report

    if not feed.title:
        report.add("missing-feed-title", "error", "the feed has no title", "feed")

    if feed.kind == "atom":
        if not feed.updated_text:
            report.add("missing-feed-updated", "error", "an Atom feed needs an <updated> date", "feed")
        elif feed.updated is None:
            report.add("bad-date", "error", "feed <updated> is not an RFC 3339 date: %r" % feed.updated_text, "feed")
        if not feed.self_link:
            report.add("missing-self-link", "warning", 'no <link rel="self">, so readers cannot discover the feed address itself', "feed")
        if not feed.has_author:
            report.add("missing-author", "warning", "no author on the feed or on any entry", "feed")
    else:
        if not feed.link:
            report.add("missing-feed-link", "error", "the channel has no <link>", "channel")
        else:
            _check_link(report, feed.link, "channel", "bad-feed-link")
        if feed.kind == "rss" and not feed.description:
            report.add("missing-feed-description", "error", "the channel has no <description>", "channel")
        if feed.updated_text and feed.updated is None:
            report.add("bad-date", "warning", "channel date is not a valid RFC 822 date: %r" % feed.updated_text, "channel")

    if not feed.entries:
        report.add("empty-feed", "warning", "the feed has no items, so readers show nothing", "feed")

    seen_guid = {}
    seen_link = {}
    previous_date = None
    for entry in feed.entries:
        where = "item %d" % entry.position
        if not entry.title:
            report.add("missing-entry-title", "warning", "item has no title", where)
        if feed.kind == "atom":
            if not entry.guid:
                report.add("missing-entry-id", "error", "Atom entry has no <id>", where)
            if not entry.link:
                report.add("missing-entry-link", "warning", "entry has no alternate link", where)
            if not entry.date_text:
                report.add("missing-entry-date", "warning", "entry has no <published> or <updated>", where)
        else:
            if not entry.link and not entry.guid:
                report.add("missing-entry-link", "error", "item has neither a link nor a guid", where)
            if not entry.date_text:
                report.add("missing-entry-date", "warning", "item has no pubDate", where)
        if entry.date_text and entry.date is None:
            report.add("bad-date", "error", "date cannot be read: %r" % entry.date_text, where)
        _check_link(report, entry.link, where, "bad-entry-link")

        if entry.guid:
            if entry.guid in seen_guid:
                report.add("duplicate-id", "error", "same id as item %d (%r); readers will drop one of them" % (seen_guid[entry.guid], entry.guid), where)
            else:
                seen_guid[entry.guid] = entry.position
        if entry.link:
            if entry.link in seen_link:
                report.add("duplicate-link", "warning", "same link as item %d" % seen_link[entry.link], where)
            else:
                seen_link[entry.link] = entry.position

        if entry.date is not None:
            if previous_date is not None and entry.date > previous_date:
                report.add("out-of-order", "warning", "this item is newer than the one before it; readers expect newest first", where)
            previous_date = entry.date

        for number, enclosure in enumerate(entry.enclosures, start=1):
            label = "%s enclosure %d" % (where, number)
            if not enclosure.url:
                report.add("bad-enclosure", "error", "enclosure has no url", label)
            elif not ABSOLUTE_RE.match(enclosure.url):
                report.add("bad-enclosure", "error", "enclosure url is not absolute: %r" % enclosure.url, label)
            if not enclosure.length:
                report.add("bad-enclosure", "warning", "enclosure has no length in bytes", label)
            elif not LENGTH_RE.match(enclosure.length):
                report.add("bad-enclosure", "error", "enclosure length must be a number of bytes, not %r" % enclosure.length, label)
            if not enclosure.mime_type:
                report.add("bad-enclosure", "warning", "enclosure has no type", label)
    return report
