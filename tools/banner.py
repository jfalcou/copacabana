#!/usr/bin/env python3
##======================================================================================================================
##  SPDX-FileCopyrightText: Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
"""Check that each file begins with the license banner of its closest REUSE.toml, or write that banner with --fix.

The holder and the license come from the table whose path is "**". The script leaves unchanged a file whose syntax has
no banner form, and a file named by a table whose precedence is "override". copacabana's pre-commit hook `banner` runs
this script.

The doctests run with ``python3 -m doctest tools/banner.py``.

  tools/banner.py [--fix] <file>...
"""
import argparse
import pathlib
import re
import sys

import tomllib

WIDTH = 120

KINDS = {
    "cpp": {".hpp", ".cpp", ".h", ".hh", ".cc", ".cxx", ".ipp", ".tpp", ".cu"},
    "hash": {".cmake", ".py", ".sh", ".yml", ".yaml", ".cff", ".properties", ".doxyfile", ".cfg"},
    "slash": {".js"},
    "percent": {".bib", ".tex"},
    "markup": {".html", ".xml", ".svg"},
    "css": {".css"},
}

HASH_NAMES = {"CMakeLists.txt", "Dockerfile", "Doxyfile", ".gitignore", ".gitattributes", ".clang-format",
              ".clang-tidy"}

LEADS = {"cpp": "//", "hash": "##", "slash": "//", "percent": "%"}

OPENERS = {"markup": ("<!--", "-->"), "css": ("/*", "*/")}

PREAMBLE = re.compile(r"#!|<!doctype|<\?xml", re.IGNORECASE)

LICENSED = re.compile(r"Copyright|SPDX-License-Identifier")


# REUSE-IgnoreStart
def kind_of(path: pathlib.Path) -> str | None:
    """A file's comment syntax, read from its name once a trailing .in is dropped.

    >>> [kind_of(pathlib.Path(name)) for name in ("a.hpp", "CMakeLists.txt", "config.cmake.in", "logo.svg", "notes.md")]
    ['cpp', 'hash', 'hash', 'markup', None]
    >>> kind_of(pathlib.Path("CITATION.cff"))
    'hash'
    """
    name = path.name.removesuffix(".in")
    if name in HASH_NAMES:
        return "hash"
    suffix = pathlib.PurePath(name).suffix
    return next((kind for kind, suffixes in KINDS.items() if suffix in suffixes), None)


def banner(kind: str, holder: str, license: str) -> list[str]:
    """A syntax's banner lines, with their bars drawn to the 120th column.

    >>> lines = banner("cpp", "MYLIB Project Contributors", "BSL-1.0")
    >>> len(lines[0]), lines[0] == lines[-1], set(lines[0][2:])
    (120, True, {'='})
    >>> lines[1:-1]
    ['/*', '  SPDX-FileCopyrightText: MYLIB Project Contributors', '  SPDX-License-Identifier: BSL-1.0', '*/']
    >>> banner("hash", "MYLIB Project Contributors", "BSL-1.0")[1:-1]
    ['##  SPDX-FileCopyrightText: MYLIB Project Contributors', '##  SPDX-License-Identifier: BSL-1.0']
    >>> banner("markup", "MYLIB Project Contributors", "BSL-1.0")
    ['<!--', '  SPDX-FileCopyrightText: MYLIB Project Contributors', '  SPDX-License-Identifier: BSL-1.0', '-->']
    """
    tags = [f"SPDX-FileCopyrightText: {holder}", f"SPDX-License-Identifier: {license}"]
    if kind in OPENERS:
        opener, closer = OPENERS[kind]
        return [opener, *(f"  {tag}" for tag in tags), closer]
    lead = LEADS[kind]
    bar = lead + "=" * (WIDTH - len(lead))
    if kind == "cpp":
        return [bar, "/*", *(f"  {tag}" for tag in tags), "*/", bar]
    return [bar, *(f"{lead}  {tag}" for tag in tags), bar]


def pattern(glob: str) -> re.Pattern:
    """A REUSE.toml path as a regular expression, in which ** matches across directories and * does not.

    >>> [bool(pattern("**/CPM.cmake").fullmatch(path)) for path in ("CPM.cmake", "cmake/CPM.cmake", "a/b/CPM.cmake")]
    [True, True, True]
    >>> [bool(pattern("doc/*.svg").fullmatch(path)) for path in ("doc/logo.svg", "doc/img/logo.svg")]
    [True, False]
    """
    parts = re.split(r"(\*\*/|\*\*|\*)", glob)
    table = {"**/": "(?:.*/)?", "**": ".*", "*": "[^/]*"}
    return re.compile("".join(table.get(part, re.escape(part)) for part in parts))


def paths_of(table: dict) -> list[str]:
    found = table.get("path", [])
    return [found] if isinstance(found, str) else list(found)


class Settings:
    """A checkout's REUSE.toml files, each read once."""

    def __init__(self, root: pathlib.Path):
        self.root = root
        self.read: dict[pathlib.Path, dict | None] = {}

    def toml(self, folder: pathlib.Path) -> dict | None:
        if folder not in self.read:
            file = folder / "REUSE.toml"
            self.read[folder] = tomllib.loads(file.read_text(encoding="utf-8")) if file.is_file() else None
        return self.read[folder]

    def chain(self, path: pathlib.Path) -> list[tuple[pathlib.Path, dict]]:
        """Every REUSE.toml from a file's folder up to the root, the closest first."""
        found, folder = [], path.parent
        while True:
            if (settings := self.toml(folder)) is not None:
                found.append((folder, settings))
            if folder == self.root or folder == folder.parent:
                return found
            folder = folder.parent

    def expected(self, path: pathlib.Path) -> tuple[str, str] | None:
        """A file's holder and license, or nothing when an override table names it or no table covers it."""
        chain = self.chain(path)
        for folder, settings in chain:
            relative = path.relative_to(folder).as_posix()
            for table in settings.get("annotations", []):
                if table.get("precedence") == "override" and any(pattern(p).fullmatch(relative)
                                                                 for p in paths_of(table)):
                    return None
        for _, settings in chain:
            for table in settings.get("annotations", []):
                if "**" in paths_of(table):
                    return table["SPDX-FileCopyrightText"], table["SPDX-License-Identifier"]
        return None


def start_of(lines: list[str]) -> int:
    return 1 if lines and PREAMBLE.match(lines[0]) else 0


def is_bar(line: str, lead: str) -> bool:
    return line.startswith(lead) and len(line) > len(lead) + 10 and set(line[len(lead):]) == {"="}


def old_banner(lines: list[str], kind: str, start: int) -> tuple[int, int] | None:
    """Give the line range of a banner in an older form, which --fix replaces.

    >>> old = ["##" + "=" * 98, "##  KUMI - Compact Tuple Tools", "##  Copyright : KUMI Project Contributors",
    ...        "##" + "=" * 98, "project(kumi)"]
    >>> old_banner(old, "hash", 0), old_banner(["#!/bin/sh", *old], "hash", 1)
    ((0, 4), (1, 5))
    >>> old_banner(["<svg>", "<!-- Copyright : KUMI Project Contributors -->", "</svg>"], "markup", 0)
    (1, 2)
    >>> old_banner(["##" + "=" * 118, "## Builds the tests.", "##" + "=" * 118], "hash", 0) is None
    True
    """
    if kind in OPENERS:
        opener, closer = OPENERS[kind]
        for first in range(start, min(start + 3, len(lines))):
            if lines[first].lstrip().startswith(opener):
                last = next((i for i in range(first, min(first + 8, len(lines))) if closer in lines[i]), None)
                if last is not None and any(LICENSED.search(line) for line in lines[first:last + 1]):
                    return first, last + 1
        return None
    lead = LEADS[kind]
    if start < len(lines) and is_bar(lines[start], lead):
        last = next((i for i in range(start + 1, min(start + 10, len(lines))) if is_bar(lines[i], lead)), None)
        if last is not None and any(LICENSED.search(line) for line in lines[start + 1:last]):
            return start, last + 1
    return None
# REUSE-IgnoreEnd


def check(path: pathlib.Path, settings: Settings, fix: bool) -> bool:
    """Tell whether a file begins with its banner, and under --fix write the banner into a file that lacks it."""
    kind = kind_of(path)
    if kind is None or path.name == "REUSE.toml" or (holder := settings.expected(path.resolve())) is None:
        return True

    try:
        lines = path.read_text(encoding="utf-8").split("\n")
    except UnicodeDecodeError as error:
        line = error.object.count(b"\n", 0, error.start) + 1
        print(f"{path}:{line}: not valid UTF-8, byte {error.object[error.start]:#04x}")
        return False

    wanted = banner(kind, *holder)
    start = start_of(lines)
    if lines[start:start + len(wanted)] == wanted:
        return True

    if not fix:
        line = next(i for i, want in enumerate(wanted) if start + i >= len(lines) or lines[start + i] != want)
        print(f"{path}:{start + line + 1}: the license banner differs, expected: {wanted[line]}")
        return False

    old = old_banner(lines, kind, start)
    if old and kind in OPENERS and any(not LICENSED.search(line) and line.strip() not in OPENERS[kind]
                                       for line in lines[old[0]:old[1]]):
        print(f"{path}:{old[0] + 1}: the banner shares its comment with other text, to be written by hand")
        return False
    first, last = old if old else (start, start)
    lines[first:last] = []
    lines[start:start] = wanted
    path.write_text("\n".join(lines), encoding="utf-8")
    print(f"{path}: banner {'replaced' if old else 'added'}")
    return False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fix", action="store_true", help="write the banner of each file that differs")
    parser.add_argument("files", nargs="*", type=pathlib.Path)
    args = parser.parse_args(argv)

    settings = Settings(pathlib.Path.cwd().resolve())
    results = [check(path, settings, args.fix) for path in args.files if path.is_file()]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
