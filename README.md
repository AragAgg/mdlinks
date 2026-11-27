Mdlinks walks a folder of Markdown notes and complains, line by line, about every relative link that points at a file or heading that no longer exists.

Documentation folders rot quietly. A file gets renamed, a section title is reworded, and a dozen links that used to work now lead nowhere. Mdlinks is a single Python file that finds those links. It reads every Markdown file under the paths you give it, extracts the links, resolves the relative ones against the file that contains them, and reports the ones that fail. It never touches the network, so it is fast and safe to run in any build step.

## Install

Mdlinks needs Python 3.8 or newer and no third-party packages. Copy `mdlinks.py` somewhere convenient and run it with Python:

```
python3 mdlinks.py --version
```

If you prefer a command on your path, make the file executable and link it as `mdlinks`. The tests use only `unittest` and run with `python3 test_mdlinks.py`.

## Usage

Suppose a `docs` folder holds two files. `docs/guide.md` contains:

```
# Guide

See [setup](setup.md#install) and [faq](faq.md).

## Usage
Back to [top](#guide) or [usage](#usages).
```

and `docs/setup.md` contains a heading called Install. Running `python3 mdlinks.py docs` prints:

```
docs/guide.md:3: missing file: faq.md
docs/guide.md:6: missing anchor: #usages
checked 2 file(s), 2 problem(s)
```

The exit status is 1 when anything is reported and 0 when everything resolves, so the command can fail a continuous integration job directly. To check only that target files exist and ignore headings, add `--no-anchors`:

```
python3 mdlinks.py docs --no-anchors
docs/guide.md:3: missing file: faq.md
checked 2 file(s), 1 problem(s)
```

With no arguments, mdlinks checks the current directory recursively. You can pass any mix of files and directories.

## What counts as a link

Mdlinks looks at three kinds of reference:

- Inline links, such as `[text](path.md#section)`, including an optional quoted title.
- Inline images, such as `![diagram](img/flow.png)`.
- Reference definitions at the start of a line, such as `[spec]: ../spec.md`.

Links with a scheme, such as `https:` or `mailto:`, and protocol-relative links beginning with `//` are skipped. Anything inside a fenced code block, whether fenced with backticks or tildes, is ignored, and so is anything inside an inline code span. Percent-encoded paths such as `my%20notes.md` are decoded before the file is looked up.

## How anchors are matched

When a link has a fragment and the target is a Markdown file, the fragment must match a heading in that file. Heading text is turned into a slug by removing inline formatting and link syntax, lowercasing, dropping punctuation other than hyphens and underscores, and replacing spaces with hyphens. If the same slug appears twice in one file, the second gets the suffix `-1`, the third `-2`, and so on. Explicit anchors written as HTML, for example `<a name="old-section"></a>` or an element with an `id` attribute, are also accepted. A link that is only a fragment, such as `#guide`, is checked against the file it appears in. Fragments are compared without regard to case.

## Options

| Option | Meaning |
| --- | --- |
| `paths` | Files or directories to check. Defaults to the current directory. |
| `--no-anchors` | Check that target files exist but do not validate heading fragments. |
| `--exclude DIR` | Skip directories with this name. May be repeated. |
| `--json` | Print the problems as a JSON list of objects with `file`, `line`, `target` and `problem`. |
| `-q`, `--quiet` | Do not print the summary line. |
| `--version` | Print the version and exit. |

Directories named `.git`, `node_modules`, `.venv` and `__pycache__` are always skipped. Only files ending in `.md` or `.markdown` are scanned.

## Limitations

- External URLs are never fetched, so a dead website link is not detected.
- Only links whose target is a Markdown file get anchor checking. A fragment on a link to an HTML page or a source file is accepted without inspection.
- Links in raw HTML tags, such as `<a href="...">`, are not extracted. Only the Markdown link syntax is parsed.
- Reference-style links of the form `[text][label]` are validated through their definition line, but a label with no definition is not reported.
- Setext headings, written with underlines of equals signs or dashes, are not recognised as anchors. Use the hash style.
- Slug rules follow the common hyphenated convention. Renderers that handle accented or non-Latin characters differently may disagree on a few headings.
- Links are matched one line at a time, so a link whose target is split across two lines is missed.

## Using it in CI

Because the exit status is meaningful and the output is one problem per line, a typical job needs a single step:

```
python3 mdlinks.py README.md docs --exclude vendor
```

Use `--json` if you want to post results somewhere else.

## Testing

```
python3 test_mdlinks.py
```

The tests build temporary folders and cover slug generation, duplicate headings, HTML anchors, code fences, inline code, reference definitions, missing files, missing anchors and exit codes.

## License

MIT. See the `LICENSE` file for the full text. Copyright belongs to the authors.
