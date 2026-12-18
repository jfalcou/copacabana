#!/usr/bin/env python3
##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
"""Report the faults of a built Doxygen site that Doxygen does not warn about.

    tools/doxygen_pages.py build/doc

The pages written by hand are read:

- the main page.
- the pages of the Markdown files and of the @page blocks.
- the groups.

Three faults are reported, one line per fault, and the tool exits 1 when it reports one:

- a page under twenty words, which a dropped page leaves behind.
- a link whose text is a code name, with ``_`` or ``::``, and names another entity than its target.
- a ``@ref``, a ``\\ref``, a ``](@``, or a ``] "`` outside the code, which Doxygen left as written.
"""
import html.parser
import pathlib
import re
import sys

MIN_WORDS = 20
LEFTOVER = re.compile(r'@ref|\\ref|\]\(@|\] "')


class Page(html.parser.HTMLParser):
    """The prose, the code, and the links of the contents of a page.

    >>> page = Page('<div class="contents"><p>See <a class="el" href="a.html" title="lib::other">lib::thing</a>.</p>'
    ...             '<div class="fragment"><div class="line">@ref x</div></div><p>@ref y</p></div>')
    >>> page.links
    [('lib::other', 'lib::thing')]
    >>> page.prose.split()
    ['See', 'lib::thing', '.', '@ref', 'y']
    >>> page.words
    7
    """

    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.depth, self.code, self.link = 0, 0, None
        self.prose, self.words, self.links = "", 0, []
        self.feed(text.split('<div class="contents">', 1)[-1])

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "div":
            self.depth += 1
            if self.code or "fragment" in (attrs.get("class") or "").split():
                self.code += 1
        elif tag in ("pre", "code"):
            self.code += 1
        elif tag == "a" and "el" in (attrs.get("class") or "").split() and attrs.get("title"):
            self.link = [attrs["title"], ""]

    def handle_endtag(self, tag):
        if tag == "div":
            self.depth -= 1
            self.code = max(self.code - 1, 0) if self.code else 0
        elif tag in ("pre", "code"):
            self.code = max(self.code - 1, 0)
        elif tag == "a" and self.link:
            self.links.append((self.link[0], self.link[1].strip()))
            self.link = None

    def handle_data(self, data):
        self.words += len(data.split())
        if self.link:
            self.link[1] += data
        if not self.code:
            self.prose += data + " "


def name(text):
    """The last component of a qualified name, without its template arguments.

    >>> name("lib::detail::thing< T >")
    'thing'
    """
    return re.sub(r"\s*<.*", "", text).split("::")[-1].strip()


def wrong_link(title, text):
    """Whether a link whose text is a code name points to another entity.

    >>> wrong_link("eve::value", "floating_value")
    True
    >>> wrong_link("eve::logical_value", "Logical value")
    False
    >>> wrong_link("kumi::tuple", "kumi::tuple")
    False
    >>> wrong_link("kumi::tuple< Ts... >", "tuple")
    False
    >>> wrong_link("Computes a common type.", "eve::common_type")
    False
    """
    code = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(::[A-Za-z_][A-Za-z0-9_]*)*")
    named = re.fullmatch(code.pattern + r"(\s*<.*>)?", title)
    return bool(named and code.fullmatch(text)) and ("_" in text or "::" in text) and name(text) != name(title)


def handwritten(root):
    """Yield the pages written by hand, found by their name or by their PageDoc block."""
    for page in sorted(root.glob("*.html")):
        if page.name == "index.html" or page.name.startswith("group__"):
            yield page
        elif '<div class="PageDoc">' in page.read_text(encoding="utf-8", errors="replace"):
            yield page


def faults(root):
    """Each fault of the site, as a page and a message."""
    for path in handwritten(root):
        page = Page(path.read_text(encoding="utf-8", errors="replace"))
        if page.words < MIN_WORDS:
            yield path.name, "%d words, under %d" % (page.words, MIN_WORDS)
        for title, text in page.links:
            if wrong_link(title, text):
                yield path.name, "the text '%s' links to %s" % (text, title)
        for found in LEFTOVER.finditer(page.prose):
            around = " ".join(page.prose[max(found.start() - 30, 0):found.end() + 20].split())
            yield path.name, "'%s' left as written in '%s'" % (found.group(0), around)


def main():
    if len(sys.argv) != 2 or not pathlib.Path(sys.argv[1], "index.html").is_file():
        sys.exit("usage: doxygen_pages.py <directory of a built Doxygen site>")
    found = list(faults(pathlib.Path(sys.argv[1])))
    for page, message in found:
        print("%s: %s" % (page, message))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
