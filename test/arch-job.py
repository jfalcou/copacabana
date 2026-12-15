#!/usr/bin/env python3
##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
"""Check the jobs tools/arch_job.py plans, runs, and reports, on the two projects of test/arch-job.

    python3 test/arch-job.py <copacabana source directory>

The sample is one test, which an option stops at the configure, at the build, at its run, or under valgrind: each row
is one outcome, and the reports are read back. Four of its rows run again from a file without a valgrind job. The
slots project is eight pauses per row, which mark their start and their end in one file, so the most pauses running
at once is read from it. The comment is posted to a server of this script, which keeps the calls it gets. The check
needs CMake, a C++ compiler, valgrind, and a ninja and a ctest that take their slots from a jobserver, which the image
of the builds has.
"""
import http.server
import json
import os
import pathlib
import re
import shutil
import sys
import tempfile
import threading
import urllib.parse

from checks import cli, expect, report, run


def job(tool, project, name, summary=None, spec=None):
    """Run one job of a project outside GitHub, or with its summary file: the process, its report, its directory.

    The job is named in the file of the project, or given as `plan` printed it, which is how the workflow gives it.
    """
    out = project.parent / "out" / name
    env = {key: value for key, value in os.environ.items() if not key.startswith("GITHUB_")}
    if summary:
        env["GITHUB_STEP_SUMMARY"] = str(summary)
    given = ["--spec", spec] if spec else ["--file", project.name + ".json", "--job", name]
    done = run(sys.executable, str(tool), "run", *given, "--out", str(out), cwd=project, env=env, timeout=600)
    try:
        read = json.loads((out / "report.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        read = {"variants": []}
    return done, read, out


class Forge(http.server.BaseHTTPRequestHandler):
    """The comments of one pull request as the API serves them, thirty per page unless asked, and every call received.

    With `refused`, a call that writes gets the answer of a token without the permission.
    """
    comments, calls, refused = [], [], False

    def answer(self):
        size = int(self.headers.get("Content-Length") or 0)
        sent = json.loads(self.rfile.read(size)) if size else None
        place = urllib.parse.urlsplit(self.path)
        asked = {key: int(value[0]) for key, value in urllib.parse.parse_qs(place.query).items()}
        self.calls.append((self.command, place.path, self.headers.get("Authorization"), sent))
        size, index = asked.get("per_page", 30), asked.get("page", 1)
        found = self.comments[size * (index - 1):size * index] if self.command == "GET" else {}
        if self.refused and self.command != "GET":
            found = {"message": "Resource not accessible by integration"}
        data = json.dumps(found).encode()
        self.send_response(403 if "message" in found else 200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_GET = do_PATCH = do_POST = answer

    def log_message(self, *args):
        pass


def posted(tool, text, comments, refused=False):
    """Post a comment to a pull request that has `comments`: the process, and the calls the server received."""
    Forge.comments, Forge.calls, Forge.refused = comments, [], refused
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Forge)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    env = dict(os.environ, GITHUB_API_URL="http://127.0.0.1:%d" % server.server_port, GITHUB_REPOSITORY="owner/name",
               GITHUB_TOKEN="check", no_proxy="127.0.0.1")
    done = run(sys.executable, str(tool), "post", str(text), "--pr", "7", env=env, timeout=60)
    server.shutdown()
    server.server_close()
    return done, Forge.calls


def statuses(read):
    return {(one["row"], one["config"]): one["status"] for one in read["variants"]}


def causes(read, row):
    debug = [one for one in read["variants"] if (one["row"], one["config"]) == (row, "Debug")]
    return [found for one in debug for found in one["causes"]]


def line_of(path, text):
    lines = path.read_text(encoding="utf-8").splitlines()
    return 1 + next(index for index, line in enumerate(lines) if text in line)


def said(done):
    return done.stdout[-300:] + done.stderr[-300:]


def main(root: str = ".") -> int:
    root = pathlib.Path(root).resolve()
    tool = root / "tools/arch_job.py"
    both = ("Debug", "Release")

    doctests = run(sys.executable, "-m", "doctest", str(tool))
    expect("the doctests of the tool pass", doctests.returncode == 0, doctests.stdout[-300:])

    with tempfile.TemporaryDirectory() as tmp:
        projects = pathlib.Path(tmp, "projects")
        shutil.copytree(root / "test/arch-job", projects)
        sample, slots = projects / "sample", projects / "slots"

        done, read, passing = job(tool, sample, "sample")
        expect("a job whose variants all pass exits 0", done.returncode == 0, said(done))
        expect("a row built and tested passes, a leak included, and a row with test: false is built",
               {key: status for key, status in statuses(read).items() if key[0] not in ("prepared", "preset targets")}
               == {**{(row, config): "passed" for row in ("sound", "leak") for config in both},
                   **{("built only", config): "built" for config in both}}, statuses(read))
        expect("a row without build-targets builds the targets of its build preset, through an inherits and an include",
               [statuses(read).get(("preset targets", config)) for config in both] == ["passed", "passed"],
               causes(read, "preset targets") or statuses(read))
        expect("a row configures behind its wrapper, after its setup script sourced by bash without arguments",
               [statuses(read).get(("prepared", config)) for config in both] == ["passed", "passed"],
               causes(read, "prepared") or statuses(read))

        summary = pathlib.Path(tmp, "summary.md")
        done, read, failing = job(tool, sample, "broken", summary=summary)
        expect("a job with a failed variant exits 1", done.returncode == 1, said(done))
        expect("each variant names the stage that stopped it",
               statuses(read) == {**{("wrong answer", config): "tests failed" for config in both},
                                  **{("no answer", config): "build failed" for config in both},
                                  **{("no answer by make", config): "build failed" for config in both},
                                  **{("no link", config): "build failed" for config in both},
                                  **{("no project", config): "configure failed" for config in both}}, statuses(read))
        found = causes(read, "wrong answer")
        expect("a failed test is a cause by its name, with its output",
               [one["cause"] for one in found] == ["test answer"] and "the answer is 41" in found[0]["text"], found)
        error = line_of(sample / "answer.cpp", "= missing;")
        found = causes(read, "no answer")
        expect("a compiler error is a cause by its file and its line",
               len(found) == 1 and found[0]["cause"].startswith("answer.cpp:%d: " % error), found)
        found = causes(read, "no answer by make")
        expect("a compiler error under make is the same cause, its text without a line of make",
               len(found) == 1 and found[0]["cause"].startswith("answer.cpp:%d: " % error)
               and not any(re.match(r"g?make|\[ *\d+%\]", line) for line in found[0]["text"]), found)
        found = causes(read, "no link")
        expect("a failure without a diagnostic is a cause by its stage and its row, with the end of its log",
               [one["cause"] for one in found] == ["build failed in no link"]
               and any("undefined" in line for line in found[0]["text"]), found)
        stop = line_of(sample / "CMakeLists.txt", "SAMPLE_STOP is set")
        found = causes(read, "no project")
        expect("a configure error is a cause by its file, its line, and its message",
               [one["cause"] for one in found] == ["CMakeLists.txt:%d: [sample] - SAMPLE_STOP is set" % stop], found)
        expect("GitHub gets the log of each variant as a group",
               "::group::no answer Debug: build failed" in done.stdout, said(done))
        written = summary.read_text(encoding="utf-8") if summary.exists() else ""
        expect("the summary of the job has its grid",
               "| no answer | ❌ build failed | ❌ build failed |" in written, written[:300])

        done, read, _ = job(tool, sample, "sample valgrind")
        expect("valgrind fails the test that leaks and passes the other",
               done.returncode == 1
               and statuses(read) == {**{("sound", config): "passed" for config in both},
                                      **{("leak", config): "memcheck failed" for config in both}},
               statuses(read) or said(done))
        found = causes(read, "leak")
        expect("a leak is a cause by the name of its test, with the text of valgrind",
               [one["cause"] for one in found] == ["test answer"]
               and any(re.search(r"definitely lost: [1-9]", line) for line in found[0]["text"]), found)

        merged = json.loads((sample / "sample.json").read_text(encoding="utf-8"))
        merged["valgrind-job"] = False
        merged["rows"] = [{**{key: value for key, value in row.items() if key != "job"},
                           "memcheck": row["name"] != "prepared"}
                          for row in merged["rows"] if row["name"] in ("sound", "leak", "wrong answer", "prepared")]
        (sample / "merged.json").write_text(json.dumps(merged), encoding="utf-8")
        planned = run(sys.executable, str(tool), "plan", "merged.json", cwd=sample)
        jobs = json.loads(dict(line.split("=", 1) for line in planned.stdout.splitlines()).get("jobs", "[]"))
        done, read, _ = job(tool, sample, "merged", spec=json.dumps(jobs[0]) if jobs else "{}")
        expect("a file without a valgrind job runs valgrind in the job of its rows",
               done.returncode == 1
               and statuses(read) == {**{("sound", config): "passed" for config in both},
                                      **{("leak", config): "memcheck failed" for config in both},
                                      **{("wrong answer", config): "tests failed" for config in both},
                                      **{("prepared", config): "passed" for config in both}},
               statuses(read) or said(done))
        ran = {one["row"]: list(one["phases"]) for one in read["variants"]}
        expect("valgrind runs after the tests of a row pass, and on a row with memcheck alone",
               ran == {**{row: ["configure", "build", "test", "memcheck"] for row in ("sound", "leak")},
                       **{row: ["configure", "build", "test"] for row in ("wrong answer", "prepared")}}, ran)

        planned = run(sys.executable, str(tool), "plan", "sample.json", cwd=sample)
        jobs = dict(line.split("=", 1) for line in planned.stdout.splitlines()).get("jobs", "[]")
        comment = run(sys.executable, str(tool), "comment", str(passing), str(failing), "--jobs", jobs).stdout
        expect("the comment opens on its marker and the tally of every job",
               comment.startswith("<!-- arch-jobs -->\n### ❌ 10 of 24 variants pass\n"), comment[:120])
        expect("the comment names the one job without a report",
               re.findall(r"\*\*(.+)\*\*: no report", comment) == ["sample valgrind"], comment[:600])

        text = pathlib.Path(tmp, "comment.md")
        text.write_text(comment, encoding="utf-8")
        thread = "/repos/owner/name/issues/7/comments"
        done, calls = posted(tool, text, [])
        expect("a pull request without the comment gets it",
               done.returncode == 0 and [call[:2] + call[3:] for call in calls]
               == [("GET", thread, None), ("POST", thread, {"body": comment})], (calls, said(done)))
        expect("each call has the token of the job",
               calls and all(call[2] == "Bearer check" for call in calls), (calls, said(done)))
        others = [{"id": index, "body": "a remark"} for index in range(100)]
        done, calls = posted(tool, text, others + [{"id": 4242, "body": "<!-- arch-jobs -->\nof an earlier run"}])
        expect("the comment of an earlier run is rewritten, past the hundredth comment of the pull request",
               done.returncode == 0 and [call[:2] + call[3:] for call in calls]
               == [("GET", thread, None), ("GET", thread, None),
                   ("PATCH", "/repos/owner/name/issues/comments/4242", {"body": comment})], (calls[-2:], said(done)))
        done, calls = posted(tool, text, [], refused=True)
        expect("a call the API refuses ends the command on the answer of the API",
               done.returncode != 0 and "Resource not accessible by integration" in done.stderr, said(done))

        planned = run(sys.executable, str(tool), "plan", "slots.json", cwd=slots)
        jobs = json.loads(dict(line.split("=", 1) for line in planned.stdout.splitlines()).get("jobs", "[]"))
        done, read, _ = job(tool, slots, "slots", spec=json.dumps(jobs[0]) if jobs else "{}")
        marks = (slots / "pauses.log").read_text(encoding="utf-8").split() if done.returncode == 0 else []
        running = most = 0
        for mark in marks:
            running += 1 if mark == "+" else -1
            most = max(most, running)
        expect("the two rows of the slots project run their sixteen pauses", marks.count("+") == 16, said(done))
        expect("two rows on three slots run three pauses at once and never four", most == 3, most)

    return report("The architecture jobs")


if __name__ == "__main__":
    cli(main)
