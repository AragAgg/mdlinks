#!/usr/bin/env python3
"""mdlinks: report broken relative links and missing heading anchors in Markdown files."""
import argparse
import json
import os
import re
import sys
from urllib.parse import unquote

__version__ = "0.2.0"
INLINE = re.compile(r"!?\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)")
REFDEF = re.compile(r"^ {0,3}\[[^\]]+\]:\s*<?(\S+?)>?(?:\s|$)")
FENCE = re.compile(r"^ {0,3}(```|~~~)")
HEADING = re.compile(r"^ {0,3}#{1,6}\s+(.*?)\s*#*\s*$")
HTML_ANCHOR = re.compile(r"""<a\s[^>]*?(?:name|id)=["']([^"']+)["']""", re.I)
SCHEME = re.compile(r"^(?:[a-zA-Z][a-zA-Z0-9+.-]*:|//)")
SKIP_DIRS = {".git", "node_modules", ".venv", "__pycache__"}


def slugify(text):
    """Hyphenated heading slug: lowercase, drop punctuation, spaces to hyphens."""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[`*_~]", "", text).strip().lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def scan(path):
    """Return (anchors, links) for one file; links are (line_number, target)."""
    anchors, links, seen, fenced = set(), [], {}, False
    with open(path, encoding="utf-8", errors="replace") as fh:
        for no, line in enumerate(fh, 1):
            if FENCE.match(line):
                fenced = not fenced
                continue
            if fenced:
                continue
            m = HEADING.match(line)
            if m:
                slug = slugify(m.group(1))
                n = seen.get(slug, 0)
                seen[slug] = n + 1
                anchors.add(slug if n == 0 else "%s-%d" % (slug, n))
            anchors.update(HTML_ANCHOR.findall(line))
            bare = re.sub(r"`[^`]*`", "", line)
            ref = REFDEF.match(bare)
            targets = [ref.group(1)] if ref else INLINE.findall(bare)
            links.extend((no, t) for t in targets)
    return anchors, links


def check_file(path, cache, check_anchors=True):
    """Return a list of (line, target, problem) for one Markdown file."""
    def info(p):
        if p not in cache:
            cache[p] = scan(p)
        return cache[p]

    problems = []
    for no, target in info(path)[1]:
        if SCHEME.match(target):
            continue
        raw, _, frag = target.partition("#")
        dest = path if not raw else os.path.normpath(os.path.join(os.path.dirname(path), unquote(raw)))
        if not os.path.exists(dest):
            problems.append((no, target, "missing file"))
        elif check_anchors and frag and os.path.isfile(dest) and dest.lower().endswith((".md", ".markdown")):
            if unquote(frag).lower() not in info(dest)[0]:
                problems.append((no, target, "missing anchor"))
    return problems


def collect(paths, exclude=()):
    for p in paths:
        if os.path.isfile(p):
            yield p
            continue
        for root, dirs, files in os.walk(p):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and d not in exclude)
            for f in sorted(files):
                if f.lower().endswith((".md", ".markdown")):
                    yield os.path.join(root, f)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="mdlinks", description=__doc__)
    ap.add_argument("paths", nargs="*", default=["."], help="files or directories (default: .)")
    ap.add_argument("--no-anchors", action="store_true", help="only check that target files exist")
    ap.add_argument("--exclude", action="append", default=[], metavar="DIR", help="directory name to skip")
    ap.add_argument("--json", action="store_true", help="print problems as JSON")
    ap.add_argument("-q", "--quiet", action="store_true", help="no summary line")
    ap.add_argument("--version", action="version", version=__version__)
    a = ap.parse_args(argv)
    cache, found, files = {}, [], 0
    for f in collect(a.paths, set(a.exclude)):
        files += 1
        found += [dict(file=f, line=n, target=t, problem=why)
                  for n, t, why in check_file(f, cache, not a.no_anchors)]
    if a.json:
        print(json.dumps(found, indent=2))
    else:
        for p in found:
            print("%s:%d: %s: %s" % (p["file"], p["line"], p["problem"], p["target"]))
        if not a.quiet:
            print("checked %d file(s), %d problem(s)" % (files, len(found)))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
