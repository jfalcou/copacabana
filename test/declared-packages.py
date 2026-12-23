#!/usr/bin/env python3
##======================================================================================================================
##  SPDX-FileCopyrightText: Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
"""Install the packages a dependencies file declares, then find them from a consumer.

The package is a local git repository whose configure stops without the option its declaration passes, so the
check covers the clone at the tag, the options, the install into the prefix, and the find_package of a consumer.

  python3 test/declared-packages.py <copacabana source directory>
"""
import os
import pathlib
import tempfile

from checks import cli, expect, report, run

PACKAGE = """cmake_minimum_required(VERSION 3.24)
project(widget VERSION 1.0 LANGUAGES NONE)
if(NOT WIDGET_FLAG STREQUAL "ON")
  message(FATAL_ERROR "WIDGET_FLAG is '${WIDGET_FLAG}'")
endif()
file(WRITE "${PROJECT_BINARY_DIR}/widgetConfig.cmake" "set(WIDGET_FOUND TRUE)\\n")
install(FILES "${PROJECT_BINARY_DIR}/widgetConfig.cmake" DESTINATION lib/cmake/widget)
"""

CONSUMER = """cmake_minimum_required(VERSION 3.24)
project(consumer LANGUAGES NONE)
find_package(widget CONFIG REQUIRED)
"""


def main(root: str = ".") -> int:
    root = pathlib.Path(root).resolve()
    script = root / "copacabana/cmake/asset/install_dependencies.cmake"

    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        package = tmp / "widget"
        package.mkdir()
        (package / "CMakeLists.txt").write_text(PACKAGE, encoding="utf-8")
        git = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
               "GIT_COMMITTER_EMAIL": "t@t"}
        for command in (["init", "-q"], ["add", "."], ["commit", "-qm", "widget"], ["tag", "v1"]):
            run("git", "-C", str(package), *command, env=git)

        dependencies = tmp / "dependencies.cmake"
        dependencies.write_text(
            "## CPMDeclarePackage(ghost NAME ghost GIT_REPOSITORY file:///nowhere GIT_TAG v1)\n"
            "CPMDeclarePackage(\n"
            "  widget\n"
            "  NAME widget\n"
            f"  GIT_REPOSITORY {package.as_uri()}\n"
            "  GIT_TAG v1\n"
            "  SYSTEM YES\n"
            '  OPTIONS "WIDGET_FLAG ON")\n', encoding="utf-8")

        prefix = tmp / "prefix"
        out = run("cmake", f"-DDEPENDENCIES={dependencies}", f"-DSOURCE={tmp / 'deps'}", f"-DPREFIX={prefix}",
                  "-DGENERATOR=Ninja", "-P", str(script))
        expect("the declared package is installed into the prefix, with its options",
               out.returncode == 0 and (prefix / "lib/cmake/widget/widgetConfig.cmake").is_file(), out.stderr[-400:])
        expect("a declaration in a comment is left out", not (tmp / "deps/ghost").exists())

        consumer = tmp / "consumer"
        consumer.mkdir()
        (consumer / "CMakeLists.txt").write_text(CONSUMER, encoding="utf-8")
        out = run("cmake", "-S", str(consumer), "-B", str(consumer / "build"), "-G", "Ninja",
                  f"-DCMAKE_PREFIX_PATH={prefix}")
        expect("a consumer finds the package in the prefix", out.returncode == 0, out.stderr[-400:])

    return report("The packages a dependencies file declares")


if __name__ == "__main__":
    cli(main)
