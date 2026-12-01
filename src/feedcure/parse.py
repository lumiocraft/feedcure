"""Turn feed XML into a small model, remembering what could not be read."""

import email.utils
import xml.etree.ElementTree as ElementTree
from dataclasses import dataclass, field
from datetime import datetime, timezone


class ParseError(Exception):
    """The document is not XML at all."""

    def __init__(self, message, line=0, column=0):
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column


@dataclass
class Enclosure:
    url: str = ""
    length: str = ""
    mime_type: str = ""
    line: int = 0


@dataclass
class Entry:
    title: str = ""
    link: str = ""
    guid: str = ""
    date_text: str = ""
    date: datetime = None
    enclosures: list = field(default_factory=list)
    position: int = 0


@dataclass
class Feed:
    kind: str = ""          # rss, atom or rdf
    title: str = ""
    link: str = ""
    description: str = ""
    self_link: str = ""
    has_author: bool = False
    updated_text: str = ""
    updated: datetime = None
    entries: list = field(default_factory=list)


def local_name(tag):
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def text_of(element, name):
    if element is None:
        return ""
    for child in element:
        if local_name(child.tag) == name:
            return (child.text or "").strip()
    return ""


def child(element, name):
    for item in element:
        if local_name(item.tag) == name:
            return item
    return None


def children(element, name):
    return [item for item in element if local_name(item.tag) == name]


def parse_rfc822(value):
    try:
        parsed = email.utils.parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    if parsed is None:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def parse_rfc3339(value):
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def load(text):
    """Parse feed XML into a Feed. Raises ParseError for non-XML input."""
    try:
        root = ElementTree.fromstring(text)
    except ElementTree.ParseError as error:
        raise ParseError(str(error), getattr(error, "position", (0, 0))[0], getattr(error, "position", (0, 0))[1])
    kind = local_name(root.tag)
    feed = Feed()
    if kind == "rss":
        feed.kind = "rss"
        channel = child(root, "channel")
        if channel is None:
            return feed
        feed.title = text_of(channel, "title")
        feed.link = text_of(channel, "link")
        feed.description = text_of(channel, "description")
        feed.updated_text = text_of(channel, "lastBuildDate") or text_of(channel, "pubDate")
        feed.updated = parse_rfc822(feed.updated_text) if feed.updated_text else None
        for position, item in enumerate(children(channel, "item"), start=1):
            entry = Entry(position=position)
            entry.title = text_of(item, "title")
            entry.link = text_of(item, "link")
            guid_element = child(item, "guid")
            if guid_element is not None:
                entry.guid = (guid_element.text or "").strip()
                if not entry.link and (guid_element.get("isPermaLink") or "").lower() != "false":
                    entry.link = entry.guid
            entry.date_text = text_of(item, "pubDate") or text_of(item, "date")
            entry.date = parse_rfc822(entry.date_text) if entry.date_text else None
            for enclosure in children(item, "enclosure"):
                entry.enclosures.append(
                    Enclosure(
                        url=(enclosure.get("url") or "").strip(),
                        length=(enclosure.get("length") or "").strip(),
                        mime_type=(enclosure.get("type") or "").strip(),
                    )
                )
            feed.entries.append(entry)
        return feed

    if kind == "RDF":
        feed.kind = "rdf"
        channel = child(root, "channel")
        if channel is not None:
            feed.title = text_of(channel, "title")
            feed.link = text_of(channel, "link")
            feed.description = text_of(channel, "description")
            feed.updated_text = text_of(channel, "date")
            feed.updated = parse_rfc3339(feed.updated_text) if feed.updated_text else None
        for position, item in enumerate(children(root, "item"), start=1):
            entry = Entry(position=position)
            entry.title = text_of(item, "title")
            entry.link = text_of(item, "link")
            entry.guid = text_of(item, "about") or text_of(item, "identifier")
            entry.date_text = text_of(item, "date")
            entry.date = parse_rfc3339(entry.date_text) if entry.date_text else None
            feed.entries.append(entry)
        return feed

    if kind == "feed":
        feed.kind = "atom"
        feed.title = text_of(root, "title")
        feed.description = text_of(root, "subtitle")
        feed.updated_text = text_of(root, "updated")
        feed.updated = parse_rfc3339(feed.updated_text) if feed.updated_text else None
        feed.has_author = child(root, "author") is not None
        for link in children(root, "link"):
            rel = (link.get("rel") or "alternate").lower()
            href = (link.get("href") or "").strip()
            if rel == "self":
                feed.self_link = href
            elif rel == "alternate" and not feed.link:
                feed.link = href
        for position, entry_element in enumerate(children(root, "entry"), start=1):
            entry = Entry(position=position)
            entry.title = text_of(entry_element, "title")
            entry.guid = text_of(entry_element, "id")
            for link in children(entry_element, "link"):
                rel = (link.get("rel") or "alternate").lower()
                if rel == "alternate" and not entry.link:
                    entry.link = (link.get("href") or "").strip()
            entry.date_text = text_of(entry_element, "published") or text_of(entry_element, "updated")
            entry.date = parse_rfc3339(entry.date_text) if entry.date_text else None
            if child(entry_element, "author") is not None:
                feed.has_author = True
            feed.entries.append(entry)
        return feed

    feed.kind = kind
    return feed
