#!/usr/bin/env python3
##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
"""Check that the coverage report of the example survives the deletion of one of its units.

    python3 test/coverage-reset.py <copacabana source directory>

The example is built and reported under coverage, one unit is deleted, and the report runs again in the same tree:
the notes the compiler wrote for the deleted unit stay in the tree, and gcovr stops on them unless the reset drops
them.
"""
import pathlib
import shutil
import tempfile

from checks import cli, expect, report, run


def main(root: str = ".") -> int:
    root = pathlib.Path(root).resolve()

    with tempfile.TemporaryDirectory() as tmp:
        copy = pathlib.Path(tmp)
        shutil.copytree(root / "test/example", copy / "test/example", ignore=shutil.ignore_patterns("build*"))
        shutil.copy(root / "test/assertions.cmake", copy / "test")
        (copy / "doc").mkdir()
        shutil.copy(root / "doc/logo.svg", copy / "doc")
        example, build = copy / "test/example", copy / "build"

        out = run("cmake", "--preset", "dev-coverage", "-S", example, "-B", build, "-G", "Ninja",
                  f"-DCPM_COPACABANA_SOURCE={root}", "-DCMAKE_CXX_COMPILER=g++")
        if not expect("the example configures under coverage", out.returncode == 0, out.stderr[-300:]):
            return report("Coverage after a deleted unit")

        out = run("cmake", "--build", build, "--target", "example-coverage-report")
        expect("the first report is written", out.returncode == 0, out.stdout[-300:])

        (example / "test/unit/values/clamp.cpp").unlink()
        run("cmake", build)
        out = run("cmake", "--build", build, "--target", "example-coverage-report")
        expect("the report is written again once a unit is deleted", out.returncode == 0, out.stdout[-400:])
        expect("the notes of the other units stay",
               any(build.rglob("value.cpp.gcno")) and not any(build.rglob("clamp.cpp.gcno")))

    return report("Coverage after a deleted unit")


if __name__ == "__main__":
    cli(main)
