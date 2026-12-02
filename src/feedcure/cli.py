"""Command line entry point."""

import argparse
import os
import sys
import urllib.error
import urllib.request

from . import __version__
from .check import Report, check_feed
from .parse import ParseError, load
from .report import render_json, render_text

DESCRIPTION = "Check an RSS or Atom feed before subscribers see it broken."
USER_AGENT = "feedcure/" + __version__
ACCEPTED_TYPES = ("xml", "rss", "atom", "rdf")
EPILOG = """exit codes:
  0  no problems (or only warnings without --strict)
  1  problems found and --check or --strict was given
  2  a feed could not be read
"""


def build_parser():
    parser = argparse.ArgumentParser(
        prog="feedcure",
        description=DESCRIPTION,
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("feeds", nargs="+", help="feed URLs or local XML files")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    parser.add_argument("--check", action="store_true", help="exit 1 when an error is found (for CI)")
    parser.add_argument("--strict", action="store_true", help="count warnings as failures too")
    parser.add_argument("--timeout", type=float, default=20.0, metavar="SECONDS", help="request timeout (default 20)")
    parser.add_argument("--max-bytes", type=int, default=20 * 1024 * 1024, metavar="N", help="stop reading after N bytes (default 20 MB)")
    parser.add_argument("--no-fetch", action="store_true", help="only read local files, never the network")
    parser.add_argument("--quiet", action="store_true", help="only print feeds that have problems")
    parser.add_argument("--version", action="version", version="feedcure " + __version__)
    return parser


def read_feed(target, timeout, max_bytes, no_fetch):
    """Return (body, report). A report comes back when the feed could not be read."""
    if os.path.exists(target):
        with open(target, "rb") as handle:
            return handle.read(max_bytes + 1), None
    if no_fetch:
        report = Report(target)
        report.add("no-fetch", "error", "--no-fetch was given and this is not a local file")
        return None, report
    if "://" not in target:
        report = Report(target)
        report.add("unreachable", "error", "not a local file and not a URL (needs http:// or https://)")
        return None, report
    request = urllib.request.Request(
        target,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/rss+xml, application/atom+xml, application/xml;q=0.9, */*;q=0.5",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            content_type = (response.headers.get("Content-Type") or "").lower()
            body = response.read(max_bytes + 1)
    except urllib.error.HTTPError as error:
        report = Report(target)
        report.add("http-error", "error", "server answered HTTP %s %s" % (error.code, error.reason))
        return None, report
    except (urllib.error.URLError, OSError) as error:
        report = Report(target)
        report.add("unreachable", "error", "could not fetch the feed: %s" % getattr(error, "reason", error))
        return None, report
    report = None
    if content_type and not any(token in content_type for token in ACCEPTED_TYPES):
        report = Report(target)
        report.add(
            "wrong-content-type",
            "error",
            "server sent %r, which is usually a web page rather than a feed" % content_type.split(";")[0].strip(),
        )
    return body, report


def main(argv=None):
    args = build_parser().parse_args(argv)
    reports = []
    unreadable = 0
    for target in args.feeds:
        body, early = read_feed(target, args.timeout, args.max_bytes, args.no_fetch)
        if early is not None:
            reports.append(early)
            unreadable += 1
            continue
        if len(body) > args.max_bytes:
            report = Report(target)
            report.add("too-large", "error", "feed is larger than %d bytes" % args.max_bytes)
            reports.append(report)
            unreadable += 1
            continue
        text = None
        for encoding in ("utf-8-sig", "utf-16", "latin-1"):
            try:
                text = body.decode(encoding)
                break
            except UnicodeDecodeError:
                continue
        if text is None:
            report = Report(target)
            report.add("not-text", "error", "feed bytes are not text in UTF-8, UTF-16 or Latin-1")
            reports.append(report)
            unreadable += 1
            continue
        try:
            feed = load(text)
        except ParseError as error:
            report = Report(target)
            report.add("not-xml", "error", "not valid XML: %s (line %s, column %s)" % (error.message, error.line, error.column))
            reports.append(report)
            unreadable += 1
            continue
        reports.append(check_feed(feed, target))

    if args.json:
        print(render_json(reports, __version__))
    else:
        print(render_text(reports, quiet=args.quiet))

    errors = sum(len(report.errors) for report in reports)
    warnings = sum(len(report.warnings) for report in reports)
    if unreadable:
        return 2
    if args.strict and (errors or warnings):
        return 1
    if args.check and errors:
        return 1
    return 0
