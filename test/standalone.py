#!/usr/bin/env python3
##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
"""Check the standalone header embed.py writes, on a tree of two headers.

    python3 test/standalone.py <copacabana source directory>

The main header holds its license, its guard, and a doxygen block before its first include. The included one holds
comments of every form, and the literals a comment marker can sit in: strings, a raw string, a character, digit
separators, and the /**/ that ends a multi-line macro. A project then builds the header, under a path with a space,
and again after a change in the included one.
"""
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time

from checks import cli, expect, report, run

MAIN = """//==========
/*
  LIB - the license
*/
//==========
#ifndef LIB_HPP_INCLUDED
#define LIB_HPP_INCLUDED
//==========
//! @namespace lib
//! @brief The namespace of the library
//==========
#include <lib/detail.hpp>
#endif
"""

DETAIL = """// The detail header
#ifndef LIB_DETAIL_HPP_INCLUDED
#define LIB_DETAIL_HPP_INCLUDED
#define LIB_TWICE(X) X + X                                                        \\
/**/
namespace lib
{
  /* a block comment
     on two lines */
  inline constexpr auto url    = "https://example.org/a//b"; // a trailing comment
  inline constexpr auto opener = "/* no comment here */";
  inline constexpr auto quoted = R"(<a href="//x">//</a>)";
  inline constexpr char slash  = '/';
  inline constexpr auto big    = 1'000; /* a short block */ inline constexpr int after = 1;
  inline constexpr int  twice  = LIB_TWICE(2);
}
#endif
"""

KEPT = ['"https://example.org/a//b"', '"/* no comment here */"', 'R"(<a href="//x">//</a>)"', "'/'", "1'000;",
        "after = 1", "LIB - the license"]

PROJECT = """cmake_minimum_required(VERSION 3.24)
project(lib LANGUAGES NONE)
set(COPACABANA_SOURCE_DIR "{root}")
include("{root}/copacabana/cmake/copacabana.cmake")
copa_setup_standalone(FILE lib.hpp SOURCE include ROOT lib OUTPUT "${{PROJECT_BINARY_DIR}}")
"""

GONE = ["@namespace", "The detail header", "a block comment", "on two lines", "a trailing comment", "a short block",
        "LIB_DETAIL_HPP_INCLUDED"]


def rebuilt(root, tmp, generator):
    """The header of a project, after a build, a change in the included header, and a build without a change."""
    source, build = tmp / f"a {generator} project", tmp / f"a {generator} build"
    detail, header = source / "include/lib/detail.hpp", build / "lib.hpp"
    detail.parent.mkdir(parents=True)
    detail.with_name("lib.hpp").write_text(MAIN, encoding="utf-8")
    detail.write_text(DETAIL, encoding="utf-8")
    (source / "CMakeLists.txt").write_text(PROJECT.format(root=root.as_posix()), encoding="utf-8")

    out = run("cmake", "-G", generator, "-S", str(source), "-B", str(build))
    if not expect(f"{generator}: the project configures", out.returncode == 0, out.stderr[-400:]):
        return
    build_it = ("cmake", "--build", str(build), "--target", "lib-standalone")
    out = run(*build_it)
    if not expect(f"{generator}: the target writes the header", header.is_file(), (out.stdout + out.stderr)[-400:]):
        return

    time.sleep(1.1)
    detail.write_text(DETAIL.replace("after = 1", "after = 2"), encoding="utf-8")
    out = run(*build_it)
    expect(f"{generator}: a change in an included header writes it again",
           "after = 2" in header.read_text(encoding="utf-8"), (out.stdout + out.stderr)[-400:])

    written = header.stat().st_mtime_ns
    out = run(*build_it)
    expect(f"{generator}: a build without a change does not", header.stat().st_mtime_ns == written,
           (out.stdout + out.stderr)[-400:])


def main(root: str = ".") -> int:
    root = pathlib.Path(root).resolve()

    with tempfile.TemporaryDirectory() as tmp:
        include = pathlib.Path(tmp, "include")
        (include / "lib").mkdir(parents=True)
        (include / "lib" / "lib.hpp").write_text(MAIN, encoding="utf-8")
        (include / "lib" / "detail.hpp").write_text(DETAIL, encoding="utf-8")
        header = pathlib.Path(tmp, "standalone.hpp")

        out = run(sys.executable, str(root / "copacabana/cmake/asset/embed.py"), str(include / "lib" / "lib.hpp"),
                  "-I", str(include), "-o", str(header), "--include-match", "lib/.*")
        if not expect("embed.py writes the header", out.returncode == 0, out.stderr[-300:]):
            return report("The standalone header")

        text = header.read_text(encoding="utf-8")
        for kept in KEPT:
            expect(f"the header keeps {kept}", kept in text, text[-400:])
        for gone in GONE:
            expect(f"the header drops {gone}", gone not in text, text[-400:])

        unit = pathlib.Path(tmp, "use.cpp")
        unit.write_text('#include "standalone.hpp"\nstatic_assert(lib::twice == 4 && lib::after == 1);\n',
                        encoding="utf-8")
        compiled = subprocess.run(["c++", "-std=c++20", "-fsyntax-only", str(unit)], capture_output=True, text=True,
                                  cwd=tmp)
        expect("a unit including the header compiles", compiled.returncode == 0, compiled.stderr[-400:])

        for generator, tool in (("Ninja", "ninja"), ("Unix Makefiles", "make")):
            if expect(f"{tool} is installed", shutil.which(tool)):
                rebuilt(root, pathlib.Path(tmp), generator)

    return report("The standalone header")


if __name__ == "__main__":
    cli(main)
