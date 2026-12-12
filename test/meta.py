#!/usr/bin/env python3
##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
"""Run the checks of one job of meta.yml, every one of them whatever the others return.

    python3 test/meta.py '[{"name": "Docs / Assets", "run": "node --test test/*.test.js"}]'

A check is a shell command, so globs, pipes, and $(...) work. Each check is a group of the log, a failed one is an
error annotation, and the summary GitHub renders ends on the table of the checks. The script exits 1 when a check
fails or when it is given none.
"""
import json
import os
import pathlib
import subprocess
import time

from checks import cli


def main(checks: str) -> int:
    results = []
    for check in json.loads(checks):
        print("::group::%s" % check["name"], flush=True)
        start = time.monotonic()
        status = subprocess.run(["bash", "-eo", "pipefail", "-c", check["run"]]).returncode
        print("::endgroup::", flush=True)
        if status:
            print("::error title=%s::the check exits %d" % (check["name"], status), flush=True)
        results.append((check["name"], status, time.monotonic() - start))

    failed = [name for name, status, _ in results if status]
    lines = ["### Checks of the job", "", "| | Check | Seconds |", "|---|---|---|"]
    lines += ["| %s | %s | %.0f |" % ("❌" if status else "✅", name, seconds) for name, status, seconds in results]
    lines += ["", "**%d check(s), %d failed**" % (len(results), len(failed))]
    print("\n".join(lines[-1:] + failed))
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with pathlib.Path(summary).open("a", encoding="utf-8") as out:
            out.write("\n".join(lines) + "\n")
    return 1 if failed or not results else 0


if __name__ == "__main__":
    cli(main)
