# feedcure

Check an RSS or Atom feed before subscribers see it broken.

A feed is a contract with software you do not control: podcast apps, readers, aggregators. When a date stops parsing, two items share a guid, or an enclosure length becomes `1.2 MB`, nothing errors on your side and episodes or posts quietly disappear from someone else's app. `feedcure` reads the feed the way a reader does and tells you what it cannot use. One command, standard library only.

Checked against three real public feeds (Python blog, Hacker News, Daring Fireball): no errors, and two duplicate links in the last one that are worth a look.

## Install

```sh
python3 -m pip install git+https://github.com/lumiocraft/feedcure
```

Or from a checkout, without installing:

```sh
PYTHONPATH=src python3 -m feedcure https://example.com/feed.xml
```

Python 3.8 or newer. No dependencies outside the standard library.

## Use

```sh
feedcure https://example.com/feed.xml      # fetch and check
feedcure feed.xml                          # check a local file
feedcure feeds/*.xml --check               # exit 1 when an error is found
feedcure https://example.com/feed.xml --json
```

Clean feeds and a broken one:

```
$ feedcure examples/rss-good.xml examples/atom-good.xml
examples/rss-good.xml  ok  (rss, 2 entries)
examples/atom-good.xml  ok  (atom, 1 entries)
2 feeds checked: 0 errors, 0 warnings

$ feedcure examples/rss-broken.xml
examples/rss-broken.xml  (rss, 2 entries)
  error   channel                missing-feed-link        the channel has no <link>
  error   item 1                 bad-date                 date cannot be read: '2026-11-30 09:00:00'
  error   item 1 enclosure 1     bad-enclosure            enclosure url is not absolute: '/audio/first.mp3'
  error   item 1 enclosure 1     bad-enclosure            enclosure length must be a number of bytes, not '1.2 MB'
  error   item 2                 bad-entry-link           link is not an absolute http(s) URL: '/second'
  error   item 2                 duplicate-id             same id as item 1 ('same-id'); readers will drop one of them

1 feed checked: 6 errors, 0 warnings
```

## What it looks like

Each image is a rendered card of the tool's real output, produced by running it on the files in `examples/`. Nothing is edited.

**1. The problem: a feed with the mistakes that show up in real feeds** (`examples/rss-broken.xml`)

![examples/rss-broken.xml with the broken lines marked](docs/images/1-input.png)

**2. Run it**: clean feeds pass, the broken one lists every problem

![feedcure on two clean feeds](docs/images/clean-feeds.png)

![feedcure on a broken feed](docs/images/broken-feed.png)

**3. Use the result in CI** (`--check` exits 1 on errors, `--json` for scripts)

![feedcure --check with exit code 1, and --json](docs/images/3-result.png)

## What it checks

**The document**

- is XML at all, and the root is `<rss>`, `<rdf:RDF>` or `<feed>`
- when fetched, the server sent a feed content type rather than an HTML page (the usual cause of "my feed shows as a web page")
- the response was not an HTTP error and the body is under the size limit

**Feed level**

- RSS and RSS 1.0: `title`, `link` and `description` are present; `link` is absolute; the channel date parses
- Atom: `title`, `updated` (RFC 3339) and `id`; a `link rel="self"` so readers can discover the feed address; an author somewhere
- the feed has at least one item

**Every item or entry**

- has a title
- RSS: has a link or a guid, and the link is absolute; Atom: has an `id` and an alternate link
- the date parses: RFC 822 for RSS, RFC 3339 for Atom
- the id is unique in the feed, so readers do not drop one of two items
- the link is not shared with another item
- items are newest first
- enclosures have an absolute url, a length in whole bytes and a type

## Options

| Option | What it does |
| --- | --- |
| `--json` | print the full report as JSON |
| `--check` | exit 1 when an error is found |
| `--strict` | count warnings as failures too |
| `--timeout SECONDS` | request timeout (default 20) |
| `--max-bytes N` | stop reading after N bytes (default 20 MB) |
| `--no-fetch` | only read local files, never the network |
| `--quiet` | only print feeds that have problems |
| `--version` | print the version |

## JSON output

```json
{
  "version": "0.1.0",
  "feeds": [
    {
      "source": "examples/rss-broken.xml",
      "kind": "rss",
      "entries": 2,
      "errors": 6,
      "warnings": 0,
      "issues": [
        {
          "code": "duplicate-id",
          "level": "error",
          "message": "same id as item 1 ('same-id'); readers will drop one of them",
          "where": "item 2"
        }
      ]
    }
  ],
  "summary": { "feeds": 1, "errors": 6, "warnings": 0 }
}
```

The real output has every issue; this is shortened to one. Codes are stable, so you can fail a build on a specific one.

## Exit codes

| Code | Meaning |
| --- | --- |
| 0 | no problems, or problems but neither `--check` nor `--strict` was given |
| 1 | problems found and `--check` (errors) or `--strict` (errors and warnings) was given |
| 2 | a feed could not be read: unreachable, HTTP error, not XML, or over the size limit |

## CI

```yaml
- name: Check the feed
  run: |
    pip install git+https://github.com/lumiocraft/feedcure
    feedcure https://example.com/feed.xml --check
```

## Limits

- It reads the feed, not the pages it links to. Broken article URLs need a link checker.
- Content type is checked only when the feed is fetched over HTTP; local files are read as bytes.
- Namespaced extensions (Podcasting 2.0, iTunes, Dublin Core beyond `dc:date`, Media RSS) are not interpreted. Unknown elements are ignored rather than flagged.
- Encoding is tried as UTF-8, then UTF-16, then Latin-1, so a mislabelled encoding passes rather than being reported.
- It does not validate against the full RSS or Atom schema, only the rules that make items vanish from readers.

## Tests

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

30 tests, standard library `unittest`, no network.

## License

MIT

---

Made by Lumiocraft - https://github.com/lumiocraft
