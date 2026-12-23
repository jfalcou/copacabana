#!/usr/bin/env python3
##======================================================================================================================
##  SPDX-FileCopyrightText: Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
"""The pages of the copa_* functions against the code: their parameters compared, and their examples run.

A page shows an example by @snippet from test/doc. mylib is the complete project, and each other directory has the
files of one subject, copied over it here. The commands run on a project are those of its page.

  python3 test/documentation.py <copacabana source directory>
"""
import contextlib
import os
import pathlib
import re
import shutil
import tempfile

from checks import cli, expect, report, run

PROBE = """cmake_minimum_required(VERSION 3.24)
project(probe LANGUAGES NONE)
include(${{COPACABANA_SOURCE_DIR}}/copacabana/cmake/copacabana.cmake)
macro(cmake_parse_arguments prefix options single multiple)
  message(STATUS "PARSED ${{options}};${{single}};${{multiple}}")
  return()
endmacro()
{calls}
"""

OVERFLOW = """#include <mylib/mylib.hpp>
#include <limits>

int main(int argc, char**) { return mylib::twice(std::numeric_limits<int>::max() / argc) == -2 ? 0 : 1; }
"""

REFUSED = [("clang++", "ENABLE_TSAN ENABLE_MSAN", "ThreadSanitizer cannot be combined with MemorySanitizer"),
           ("clang++", "ENABLE_ASAN ENABLE_TSAN", "ThreadSanitizer cannot be combined with AddressSanitizer"),
           ("clang++", "ENABLE_ASAN ENABLE_MSAN", "MemorySanitizer cannot be combined with AddressSanitizer"),
           ("g++", "ENABLE_MSAN", "MemorySanitizer is supported by Clang alone"),
           ("g++", "ENABLE_LSAN", "copa_setup_sanitizers: unknown argument(s) ENABLE_LSAN")]


def functions(root):
    """The copa_* functions, with their count of positional arguments and whether copacabana itself calls them."""
    sources = sorted((root / "copacabana/cmake").glob("*.cmake"))
    lines = "\n".join(source.read_text(encoding="utf-8") for source in sources).splitlines()
    code = "\n".join(line for line in lines if not line.lstrip().startswith("#"))
    found = re.findall(r"^\s*(?:function|macro)\((copa_\w+)([^)]*)\)", code, re.M)
    return {name: (len(args.split()), len(re.findall(rf"\b{name}\b", code)) > 1) for name, args in found}


def parsed(root, tmp, known, names):
    """The parameters CMake reads in each function, from a project that replaces cmake_parse_arguments."""
    calls = [f"message(STATUS \"CALL {name}\")\n{name}({' '.join(['A'] * known[name][0])})" for name in names]
    (tmp / "probe").mkdir()
    (tmp / "probe/CMakeLists.txt").write_text(PROBE.format(calls="\n".join(calls)), encoding="utf-8")
    out = run("cmake", "-S", str(tmp / "probe"), "-B", str(tmp / "probe/build"), f"-DCOPACABANA_SOURCE_DIR={root}")
    expect("the parameters of every function are read", out.returncode == 0, out.stderr[-400:])

    read = {}
    for kind, value in re.findall(r"^-- (CALL|PARSED) (.*)$", out.stdout, re.M):
        if kind == "CALL":
            name, read[value] = value, set()
        else:
            read[name] |= set(filter(None, value.split(";")))
    return read


def keywords(text):
    """The parameters named in a signature or in a table, without the values between < and >."""
    return set(re.findall(r"\b[A-Z][A-Z_]+\b", re.sub(r"<[^>]*>", "", text)))


def sections(root):
    """The sections of the pages on functions: the names, the signatures, and the names in the parameter table."""
    for page in sorted((root / "doc").glob("*.md")):
        text = page.read_text(encoding="utf-8")
        for title, body in re.findall(r"^## (copa_.*?) \{#\w+\}\n(.*?)(?=^## |\Z)", text, re.M | re.S):
            signature = re.search(r"```cmake\n(.*?)```", body, re.S).group(1)
            table = re.search(r"\*\*Parameters\*\*\n(.*?)(?=^\*\*|\Z)", body, re.M | re.S)
            rows = re.findall(r"^\| (`.*?) \|", table.group(1), re.M) if table else []
            yield re.findall(r"copa_\w+", title), signature, keywords(" ".join(rows))


def parameters(root, tmp):
    known = functions(root)
    pages = list(sections(root))
    names = [name for section, _, _ in pages for name in section]
    expect("every documented function exists", set(names) <= set(known), sorted(set(names) - set(known)))

    public = {name for name, (_, called) in known.items() if not called}
    expect("every function copacabana does not call itself is documented", public <= set(names),
           sorted(public - set(names)))

    for place in ("doc/cmake-functions.md", "doc/layout.xml"):
        text = (root / place).read_text(encoding="utf-8")
        missing = [name for name in names if not re.search(rf"\b{name}\b", text)]
        expect(f"{place} lists every documented function", not missing, missing)

    names = [name for name in names if name in known]
    read = parsed(root, tmp, known, names)
    for section, signature, table in pages:
        section = [name for name in section if name in read]
        for name in section:
            written = keywords(re.search(rf"\b{name}\((.*?)\)$", signature, re.M | re.S).group(1))
            expect(f"the signature of {name} has its parameters", written == read[name], sorted(written ^ read[name]))
        every = set().union(*(read[name] for name in section))
        expect(f"the table of {' and '.join(section)} has the same", table == every, sorted(table ^ every))


def typed(root):
    """The CMake blocks of the pages that are not signatures, and are run by no test."""
    for page in sorted((root / "doc").glob("*.md")):
        for block in re.findall(r"```cmake\n(.*?)```", page.read_text(encoding="utf-8"), re.S):
            if not re.search(r"<\w", block) and not re.fullmatch(r"copa_\w+\((?: *\[QUIET\] *)?\)\n", block):
                yield f"{page.name}: {block.splitlines()[0]}"


class Example:
    """A project of test/doc in a directory of its own, with its build tree and the output of its last command."""

    def __init__(self, root, tmp, subject):
        self.root, self.subject = root, subject
        self.source, self.build, self.out = tmp / subject / "mylib", tmp / subject / "build", ""
        shutil.copytree(root / "test/doc/mylib", self.source)
        shutil.copy(root / "test/example/cmake/CPM.cmake", self.source / "cmake")
        if subject != "mylib":
            shutil.copytree(root / "test/doc" / subject, self.source, dirs_exist_ok=True)

    def step(self, what, *command, **kwargs):
        result = run(*map(str, command), **kwargs)
        self.out = result.stdout + result.stderr
        return expect(f"{self.subject}: {what}", result.returncode == 0, self.out[-600:])

    def configure(self, *options, **kwargs):
        return self.step(" ".join(["configures", *options]), "cmake", "-S", self.source, "-B", self.build, "-G",
                         "Ninja", f"-DCPM_COPACABANA_SOURCE={self.root}",
                         f"-DFETCHCONTENT_SOURCE_DIR_COPACABANA={self.root}", *options, **kwargs)

    def refuses(self, what, error, *options):
        build = self.build.with_name("refused")
        shutil.rmtree(build, ignore_errors=True)
        out = run("cmake", "-S", str(self.source), "-B", str(build), "-G", "Ninja",
                  f"-DCPM_COPACABANA_SOURCE={self.root}", f"-DFETCHCONTENT_SOURCE_DIR_COPACABANA={self.root}", *options)
        ## CMake wraps the text of an error.
        said = " ".join(out.stderr.split())
        return self.has(f"refuses {what}", out.returncode != 0 and error in said, said[-600:])

    def target(self, name, **kwargs):
        return self.step(f"builds {name}", "cmake", "--build", self.build, "--target", name, "--parallel", "2",
                         **kwargs)

    def ctest(self, count, **kwargs):
        ran = self.step("passes its tests", "ctest", "--test-dir", self.build, "--output-on-failure", **kwargs)
        return ran and self.has(f"runs {count} test(s)", f"out of {count}\n" in self.out)

    def has(self, what, condition, saw=""):
        return expect(f"{self.subject}: {what}", condition, saw or self.out[-600:])


@contextlib.contextmanager
def tools(tmp, **scripts):
    """The environment with the given shell scripts first on the PATH, and without the CI variable."""
    where = tmp / "bin"
    where.mkdir(exist_ok=True)
    for name, script in scripts.items():
        (where / name).write_text(f"#!/bin/sh\n{script}\n", encoding="utf-8")
        (where / name).chmod(0o755)
    env = {key: value for key, value in os.environ.items() if key != "CI"}
    yield {**env, "PATH": f"{where}{os.pathsep}{env['PATH']}"}


def complete(root, tmp):
    for subject in ("mylib", "fetch-content"):
        example = Example(root, tmp, subject)
        if example.configure() and example.target("mylib-test") and example.ctest(1):
            prefix = tmp / subject / "install"
            example.step("installs", "cmake", "--install", example.build, "--prefix", prefix)
            example.has("installs its headers", (prefix / "include/mylib/mylib.hpp").is_file())


def quiet(root, tmp):
    example = Example(root, tmp, "quiet")
    example.configure()
    example.has("prints its version", "[mylib] - Setup for version 1.2" in example.out)
    example.configure("-DMYLIB_QUIET=ON")
    example.has("prints nothing when quiet", "[mylib]" not in example.out)


def packaging(root, tmp):
    example = Example(root, tmp, "packaging")
    if not example.configure("-DCMAKE_BUILD_TYPE=Debug"):
        return
    example.has("prints its version", "-- [mylib] - Setup for version 1.2.3a" in example.out)
    summary = re.findall(r"^# (-- .*)$", (example.source / "CMakeLists.txt").read_text(encoding="utf-8"), re.M)
    example.has("prints the summary of its page", summary and "\n".join(summary) in example.out)

    example.target("mylib-standalone")
    header = example.build / "mylib.hpp"
    example.has("flattens its header", header.is_file() and "<mylib/" not in header.read_text(encoding="utf-8"))

    prefix = tmp / "packaging/install"
    example.step("installs", "cmake", "--install", example.build, "--prefix", prefix)
    example.step("makes a package", "cpack", "-G", "TGZ", cwd=example.build)
    example.has("names the package after its version", list(example.build.glob("mylib-1.2.3a-*.tar.gz")))

    app = tmp / "packaging/app"
    example.step("is found by a consumer", "cmake", "-S", root / "test/doc/consumer", "-B", app, "-G", "Ninja",
                 f"-DCMAKE_PREFIX_PATH={prefix}")
    example.step("builds in a consumer", "cmake", "--build", app)
    example.step("runs in a consumer", app / "app")


def units(root, tmp):
    example = Example(root, tmp, "tests")
    if not example.configure() or not example.target("mylib-test"):
        return
    where = example.build / "unit"
    for name in ("unit.twice", "algorithm.sort", "tuple.apply", "single.joined", "samples.twice"):
        example.has(f"mylib-test builds {name}.exe", (where / f"{name}.exe").is_file())
    benchmark = example.build / "bench/benchmarks.twice.exe"
    example.has("mylib-test builds no benchmark", not benchmark.exists())
    example.ctest(6)
    example.target("mylib-bench")
    example.has("mylib-bench builds the benchmark", benchmark.is_file())


def instrumented(root, tmp):
    example = Example(root, tmp, "sanitizers")
    if example.configure("-DCMAKE_BUILD_TYPE=Debug", "-DMYLIB_ENABLE_SANITIZERS=ON"):
        example.has("enables both sanitizers", "-fsanitize=address;-fsanitize=undefined" in example.out)
        example.target("mylib-test")
        example.ctest(1)
        (example.source / "test/unit/overflow.cpp").write_text(OVERFLOW, encoding="utf-8")
        example.configure()
        example.target("mylib-test")
        env = {key: value for key, value in os.environ.items() if key != "UBSAN_OPTIONS"}
        ran = run("ctest", "--test-dir", str(example.build), "--output-on-failure", env=env)
        example.has("fails a test on a report of UBSan",
                    ran.returncode != 0 and "signed integer overflow" in ran.stdout, ran.stdout[-600:])

    project = example.source / "CMakeLists.txt"
    text = project.read_text(encoding="utf-8")
    for compiler, options, error in REFUSED:
        project.write_text(text.replace("ENABLE_ASAN ENABLE_UBSAN", options), encoding="utf-8")
        example.refuses(f"{options} with {compiler}", error, f"-DCMAKE_CXX_COMPILER={compiler}",
                        "-DMYLIB_ENABLE_SANITIZERS=ON")

    example = Example(root, tmp, "coverage")
    if example.configure("-DCMAKE_CXX_COMPILER=g++", "-DMYLIB_ENABLE_COVERAGE=ON"):
        example.target("mylib-coverage-report")
        example.has("reports the lines of its header", "lines: 100.0%" in example.out)


def compile_cost(root, tmp):
    example = Example(root, tmp, "compile-cost")
    with tools(tmp, ClangBuildAnalyzer="exit 0") as env:
        ready = example.configure("-DCMAKE_CXX_COMPILER=clang++", "-DMYLIB_COMPILE_COST=ON", "-DMYLIB_TIME_TRACE=ON",
                                  "-DMYLIB_HEAVY_POOL=3", env=env)
    if not ready:
        return
    example.has("leaves the units of doc/ out", "3 of the 4 units" in example.out)
    ninja = "\n".join(path.read_text(encoding="utf-8") for path in (example.build / "CMakeFiles").glob("rules.ninja"))
    example.has("declares the pool", re.search(r"pool heavy\s+depth = 3", ninja), ninja[:600])
    build = (example.build / "build.ninja").read_text(encoding="utf-8")
    example.has("puts the listed units in the pool", build.count("pool = heavy") == 2, build.count("pool = heavy"))
    example.target("mylib-compile-cost-report")
    example.has("writes its summary", (example.build / "compile-cost/summary.md").is_file())
    example.step("has the target of the time trace", "ninja", "-C", example.build, "-n", "mylib-time-trace")

    project = example.source / "CMakeLists.txt"
    project.write_text(project.read_text(encoding="utf-8").replace("add_subdirectory(test)\n", ""), encoding="utf-8")
    example.refuses("EXCLUDE before the units", "mylib-test has no unit yet", "-DCMAKE_CXX_COMPILER=clang++",
                    "-DMYLIB_COMPILE_COST=ON")


def tooling(root, tmp):
    for subject, options in (("documentation", ()), ("documentation-workflow", ("-DMYLIB_BUILD_DOCUMENTATION=ON",))):
        example = Example(root, tmp, subject)
        if example.configure(*options) and example.target("mylib-doxygen"):
            site = example.build / "doc"
            example.has("writes its main page", "A header-only library." in (site / "index.html").read_text("utf-8"))
            example.has("writes its tag file", (site / "mylib.tag").is_file())
            example.has("writes the pages alone", not list(example.build.rglob("latex")))

    example = Example(root, tmp, "precompiled-header")
    if example.configure() and example.target("mylib-test"):
        example.has("precompiles the header", list(example.build.rglob("cmake_pch.hxx.*ch")))
        example.ctest(1)

    example = Example(root, tmp, "hooks")
    run("git", "init", "--quiet", str(example.source))
    with tools(tmp, **{"pre-commit": 'touch "$(git rev-parse --git-path hooks)/pre-commit"'}) as env:
        example.configure(env=env)
        example.has("reminds that the hooks are missing", "Git hooks are NOT active" in example.out)
        example.target("mylib-setup-hooks", env=env)
        example.configure(env=env)
        example.has("prints no reminder once they are installed", "Git hooks" not in example.out)


def main(root: str = ".") -> int:
    root = pathlib.Path(root).resolve()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp).resolve()
        parameters(root, tmp)
        written = list(typed(root))
        expect("every CMake example of the pages comes from test/doc", not written, written)
        for check in (complete, quiet, packaging, units, instrumented, compile_cost, tooling):
            check(root, tmp)
    return report("The pages of the CMake functions")


if __name__ == "__main__":
    cli(main)
