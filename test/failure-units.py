#!/usr/bin/env python3
##======================================================================================================================
##  SPDX-FileCopyrightText: Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
"""What copa_glob_failure_unit answers, checked by breaking the source it watches.

A check that only asks "did the build fail" goes green on a typo, a missing header or a renamed
include, and proves nothing about the diagnostic it exists to pin. This edits the example's
failure test three ways and reads the verdict each time.

  python3 test/failure-units.py <copacabana source directory>
"""
import pathlib
import re
import tempfile

from checks import cli, expect, report, run

SOURCE = "test/example/test/failure/clamp_needs_ordering.cpp"


def ctest(build):
    out = run("ctest", "--test-dir", str(build), "-R", "failure", "--output-on-failure")
    return out.returncode == 0, out.stdout + out.stderr


def main(source):
    source = pathlib.Path(source).resolve()
    watched = source / SOURCE
    original = watched.read_text(encoding="utf-8")

    with tempfile.TemporaryDirectory() as tmp:
        build = pathlib.Path(tmp, "build")
        out = run("cmake", "-S", f"{source}/test/example", "-B", str(build), "-G", "Ninja",
                  f"-DCPM_COPACABANA_SOURCE={source}")
        if out.returncode:
            print(f"  FAIL  the example does not configure\n{out.stderr}")
            return 1

        try:
            # As written, it must pass: the source does not compile, and says what it fails with.
            passed, _ = ctest(build)
            expect("the source as written passes the failure test", passed)

            # Made to compile. The point of the check is that this is a failure, not a success.
            watched.write_text(original.replace("== 0", "!= 0"), encoding="utf-8")
            passed, log = ctest(build)
            expect("a source that compiles is turned down", not passed)
            expect("and turned down for compiling", passed or "written to be rejected" in log)

            # Still fails, for the wrong reason. This is the case a bare WILL_FAIL would let through.
            watched.write_text(original.replace("libexample/example.hpp", "libexample/nowhere.hpp"),
                               encoding="utf-8")
            passed, log = ctest(build)
            expect("a source failing for another reason is turned down", not passed)
            expect("and turned down for failing elsewhere", passed or "not for what it says" in log)

            # A source naming only another compiler's diagnostics has nothing to check here, and is skipped.
            watched.write_text(original.replace("// build error:", "// build error-othercc:"), encoding="utf-8")
            passed, log = ctest(build)
            expect("a source naming another compiler alone is skipped", passed and "Skipped" in log, log[-400:])

            # A source naming nothing cannot be checked, and saying so beats passing.
            watched.write_text(re.sub(r"^// build error:.*\n", "", original, flags=re.M), encoding="utf-8")
            passed, log = ctest(build)
            expect("a source naming no diagnostic is turned down", not passed)
            expect("and turned down for naming none", passed or "says nothing it should fail with" in log)
        finally:
            watched.write_text(original, encoding="utf-8")

    return report("Sources that must not compile")


if __name__ == "__main__":
    cli(main)
