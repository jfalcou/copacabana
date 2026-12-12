#!/usr/bin/env python3
##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
"""Check that test/meta.py runs every check it is given and fails when one of them does.

    python3 test/meta-runner.py <copacabana source directory>
"""
import json
import os
import pathlib
import sys
import tempfile

from checks import cli, expect, report, run


def main(root: str = ".") -> int:
    tool = pathlib.Path(root).resolve() / "test/meta.py"
    env = {key: value for key, value in os.environ.items() if key != "GITHUB_STEP_SUMMARY"}

    def meta(*commands, summary=None):
        checks = [{"name": "check %d" % index, "run": command} for index, command in enumerate(commands, 1)]
        return run(sys.executable, str(tool), json.dumps(checks), env=dict(env, **summary or {}), timeout=60)

    def said(done):
        return repr(done.stdout[-300:] + done.stderr[-300:])

    done = meta("true", "echo first | grep -c first")
    expect("a job whose checks all pass exits 0", done.returncode == 0, said(done))

    with tempfile.TemporaryDirectory() as tmp:
        mark, summary = pathlib.Path(tmp, "ran"), pathlib.Path(tmp, "summary.md")
        done = meta("true", "false | true", "touch %s" % mark, summary={"GITHUB_STEP_SUMMARY": str(summary)})
        expect("a job with a failed check exits 1", done.returncode == 1, said(done))
        expect("the check after a failed one still runs", mark.exists(), said(done))
        expect("the failed check is an error annotation, and the others are not",
               [line for line in done.stdout.splitlines() if line.startswith("::error")]
               == ["::error title=check 2::the check exits 1"], said(done))
        written = summary.read_text(encoding="utf-8") if summary.exists() else ""
        expect("the summary has a line per check",
               "| ✅ | check 1 |" in written and "| ❌ | check 2 |" in written and "| ✅ | check 3 |" in written,
               written[:300])

    done = meta()
    expect("a job without a check exits 1", done.returncode == 1, said(done))

    return report("The runner of the meta checks")


if __name__ == "__main__":
    cli(main)
