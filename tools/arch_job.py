#!/usr/bin/env python3
##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
"""Jobs of a platform matrix, one per architecture, each building and testing its variants at once.

Usage::

    tools/arch_job.py plan .github/matrices/linux.yml      # the jobs, as the output of a step
    tools/arch_job.py run --file .github/matrices/linux.yml --job linux
    tools/arch_job.py run --file .github/matrices/linux.yml --job "linux valgrind"
    tools/arch_job.py comment reports > comment.md         # the pull request comment
    tools/arch_job.py post comment.md --pr 12              # that comment, on the pull request

A variant is a row of a matrix file in one configuration. ``plan`` groups the rows by their ``job``
key, which is the name of the file by default. ``run`` takes one job: it configures each row by
its preset in ``build/jobs/<name of the row>``, under the directory of the file, then builds and
tests that tree in every configuration. A row without ``build-targets`` builds the targets of the build preset of its
name, read from the presets of the project, and the test presets are not read. The rows
run side by side under one GNU make jobserver of ``slots`` tokens, where make, ninja, and ctest take
their slots, so the job never runs more than ``slots`` processes. The rows share one source tree: a
build that writes into it takes ``slots: 1``. The rows with memcheck of a job make a second job,
``<job> valgrind``, which runs their tests under valgrind. A file with ``valgrind-job: false`` has no second job:
such a row runs its tests under valgrind in its own job, after they pass.

``run`` writes ``report.json`` and the logs under ``--out``, prints the summary GitHub renders, and
exits 1 when a variant fails or did not run. ``comment`` merges the reports of every job into one text, with the
failures grouped by cause. ``post`` writes that text on the pull request, over the comment of an earlier run, by the
API of ``GITHUB_API_URL`` on ``GITHUB_REPOSITORY`` with the token of ``GITHUB_TOKEN``. The tool needs a POSIX system,
PyYAML to read a YAML matrix file, and clients of the jobserver: GNU make 4.4, ninja 1.13, and the ctest of
CMake 3.29. A client given a count of jobs leaves the jobserver, so ``run`` drops ``CMAKE_BUILD_PARALLEL_LEVEL`` from
its environment.

The doctests run with ``python3 -m doctest tools/arch_job.py``.
"""
import argparse
import json
import os
import pathlib
import re
import shlex
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

MARKER = "<!-- arch-jobs -->"
REGISTRY = "ghcr.io/jfalcou/compilers"
TREES = "build/jobs"
MEMCHECK_OPTIONS = "--leak-check=full --errors-for-leak-kinds=definite,possible --error-exitcode=1 --num-callers=50"
KEPT_LINES = 200
COMMENT_LINES = 15
COMMENT_LIMIT = 60000
SUMMARY_LIMIT = 900000

FILE_KEYS = {"container-options": "", "timeout": 120, "test-timeout": 600, "directory": ".", "slots": 0,
             "configs": ["Debug", "Release"], "valgrind-job": True}
ROW_KEYS = {"args": "", "wrapper": "", "setup": "", "test": True}
INHERITED_KEYS = {"build-targets": "", "test-targets": "", "memcheck": False}

DIAGNOSTIC = re.compile(r"^(\S+?):(\d+)(?::\d+)?: (?:fatal )?error: (.*)$")
BUILD_STEP = re.compile(r"^(\[\d+/\d+\] |\[ *\d+%\] |FAILED: |ninja: |g?make(\[\d+\])?: )")
CMAKE_ERROR = re.compile(r"^CMake Error(?: (?:at|in) (.+?)(?::(\d+) \(\w+\))?)?:\s*(.*)$")
FAILED_TEST = re.compile(r"^\s*(\d+) - (.+) \(([^()]+)\)")
TEST_RESULT = re.compile(r"^\s*\d+/\d+ (?:Test|MemCheck)\s+#(\d+): ")


def slug(name):
    """A name as a directory and an artifact can carry it.

    >>> slug("clang libc++"), slug("aarch64 sve2"), slug("g++ / asan")
    ('clang-libc++', 'aarch64-sve2', 'g++-asan')
    """
    return re.sub(r"[^A-Za-z0-9+._]+", "-", name).strip("-")


def read(path):
    """The content of a matrix file, JSON or YAML."""
    text = pathlib.Path(path).read_text(encoding="utf-8")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        import yaml
        return yaml.safe_load(text)


def plan(specs):
    """The jobs of matrix files, given as the content of each file by its path.

    A row goes to the job its ``job`` key names, and to the job named after its file without it.
    A job takes the keys of its file, and a row the runner, the image, the targets, and the memcheck
    of its file unless it names its own. The rows of a job with both memcheck and test make the job
    that follows the others, under valgrind, unless the file says ``valgrind-job: false``. A value of
    another type than its key takes is refused here: on one, a job would build no variant, wait for a
    token, or lose a row.

    >>> jobs = plan({".github/matrices/linux.yml": {"image": "v11", "memcheck": True, "slots": 16, "rows": [
    ...     {"preset": "gcc"}, {"name": "clang 22", "preset": "clang", "memcheck": False},
    ...     {"name": "aarch64", "preset": "gcc-aarch64", "job": "arm", "test": False}]}})
    >>> [(job["name"], job["slots"], [row["name"] for row in job["rows"]]) for job in jobs[:2]]
    [('linux', 16, ['gcc', 'clang 22']), ('arm', 16, ['aarch64'])]
    >>> jobs[1]["image"], jobs[1]["slug"], jobs[1]["runs-on"]
    ('ghcr.io/jfalcou/compilers:v11', 'arm', 'ubuntu-latest')
    >>> [(job["name"], job["slug"], job["valgrind"], [row["name"] for row in job["rows"]]) for job in jobs[2:]]
    [('linux valgrind', 'linux-valgrind', True, ['gcc'])]

    One job runs on one runner, in one container, and builds each row in a tree named after it.

    >>> plan({"linux.yml": {"registry": "r", "rows": [{"preset": "gcc", "image": "v11"}, {"preset": "icpx"}]}})
    Traceback (most recent call last):
        ...
    SystemExit: linux.yml: the rows of the job linux name two values of image, r:v11 and none
    >>> plan({"linux.yml": {"rows": [{"preset": "gcc", "runs-on": "avx512"}, {"preset": "clang"}]}})
    Traceback (most recent call last):
        ...
    SystemExit: linux.yml: the rows of the job linux name two values of runs-on, avx512 and ubuntu-latest
    >>> plan({"linux.yml": {"rows": [{"preset": "gcc"}, {"preset": "gcc", "setup": "g++-16.sh"}]}})
    Traceback (most recent call last):
        ...
    SystemExit: linux.yml: two rows of the job linux are named gcc
    >>> plan({"linux.yml": {"rows": [{"preset": "gcc", "job": "x86"}]},
    ...       "cuda.yml": {"rows": [{"preset": "nvcc", "job": "x86"}]}})
    Traceback (most recent call last):
        ...
    SystemExit: linux.yml and cuda.yml both name the job x86
    >>> plan({"linux.yml": {"memcheck": True, "rows": [
    ...     {"preset": "gcc"}, {"preset": "clang", "job": "linux valgrind"}]}})
    Traceback (most recent call last):
        ...
    SystemExit: linux.yml: two jobs are named linux valgrind
    >>> plan({"linux.yml": {"configs": "Debug", "rows": [{"preset": "gcc"}]}})
    Traceback (most recent call last):
        ...
    SystemExit: linux.yml: configs is no list of configurations: 'Debug'
    >>> plan({"linux.yml": {"rows": [{"preset": "gcc", "test": "false"}]}})
    Traceback (most recent call last):
        ...
    SystemExit: linux.yml: the key test of the row gcc is 'false', and takes true or false

    Without a valgrind job, the one job of a file keeps the memcheck of its rows.

    >>> jobs = plan({"hosted.yml": {"memcheck": True, "valgrind-job": False, "rows": [{"preset": "gcc"}]}})
    >>> [(job["name"], job["valgrind"], job["valgrind-job"], job["rows"][0]["memcheck"]) for job in jobs]
    [('hosted', False, False, True)]
    >>> plan({"hosted.yml": {"valgrind-job": "no", "rows": [{"preset": "gcc"}]}})
    Traceback (most recent call last):
        ...
    SystemExit: hosted.yml: valgrind-job is 'no', and takes true or false
    """
    jobs = {}
    for path, spec in specs.items():
        if not spec.get("rows"):
            sys.exit("%s has no rows" % path)
        configs, slots = (spec.get(key, FILE_KEYS[key]) for key in ("configs", "slots"))
        if not (isinstance(configs, list) and configs and all(isinstance(one, str) for one in configs)):
            sys.exit("%s: configs is no list of configurations: %r" % (path, configs))
        if isinstance(slots, bool) or not isinstance(slots, int) or slots < 0:
            sys.exit("%s: slots is no count of processes: %r" % (path, slots))
        if not isinstance(spec.get("valgrind-job", True), bool):
            sys.exit("%s: valgrind-job is %r, and takes true or false" % (path, spec["valgrind-job"]))
        for row in spec["rows"]:
            if "preset" not in row:
                sys.exit("%s: a row names no preset: %s" % (path, row))
            name = str(row.get("job", pathlib.PurePosixPath(path).stem))
            tag = str(row.get("image", spec.get("image", "")))
            machine = {"runs-on": row.get("runs-on", spec.get("runs-on", "ubuntu-latest")),
                       "image": "%s:%s" % (spec.get("registry", REGISTRY), tag) if tag else ""}
            job = jobs.setdefault(name, dict({key: spec.get(key, default) for key, default in FILE_KEYS.items()},
                                             name=name, slug=slug(name), file=path, valgrind=False, rows=[],
                                             **machine))
            if job["file"] != path:
                sys.exit("%s and %s both name the job %s" % (job["file"], path, name))
            for key, value in machine.items():
                if job[key] != value:
                    sys.exit("%s: the rows of the job %s name two values of %s, %s and %s"
                             % (path, name, key, job[key] or "none", value or "none"))
            entry = dict({key: row.get(key, default) for key, default in ROW_KEYS.items()},
                         name=str(row.get("name", row["preset"])), preset=row["preset"])
            for key, default in INHERITED_KEYS.items():
                entry[key] = row.get(key, spec.get(key, default))
            for key, default in {**ROW_KEYS, **INHERITED_KEYS}.items():
                if type(entry[key]) is not type(default):
                    sys.exit("%s: the key %s of the row %s is %r, and takes %s"
                             % (path, key, entry["name"], entry[key],
                                "true or false" if isinstance(default, bool) else "a string"))
            try:
                shlex.split(entry["args"])
            except ValueError as error:
                sys.exit("%s: the args of the row %s do not split: %s" % (path, entry["name"], error))
            if slug(entry["name"]) in [slug(other["name"]) for other in job["rows"]]:
                sys.exit("%s: two rows of the job %s are named %s" % (path, name, entry["name"]))
            job["rows"].append(entry)
    checked = [dict(job, name=job["name"] + " valgrind", slug=job["slug"] + "-valgrind", valgrind=True,
                    rows=[row for row in job["rows"] if row["memcheck"] and row["test"]])
               for job in jobs.values() if job["valgrind-job"]]
    planned = list(jobs.values()) + [job for job in checked if job["rows"]]
    slugs = [job["slug"] for job in planned]
    for job in planned:
        if slugs.count(job["slug"]) > 1:
            sys.exit("%s: two jobs are named %s" % (job["file"], job["name"]))
    return planned


class Jobserver:
    """A GNU make jobserver over a FIFO, of `slots` tokens.

    A client of the protocol has one slot without taking a token. A row therefore takes one token
    before it starts its clients and gives it back after the last one, so the processes of every
    row together never pass `slots`.
    """

    def __init__(self, path, slots):
        os.mkfifo(path)
        self.fd = os.open(path, os.O_RDWR)
        os.write(self.fd, b"+" * slots)
        self.flags = "-j --jobserver-auth=fifo:%s" % path

    def __enter__(self):
        os.read(self.fd, 1)

    def __exit__(self, *error):
        os.write(self.fd, b"+")


def shell(row, command):
    """The command as a row runs it, after its setup script when it names one.

    The script is sourced without arguments, a bare `source` giving it those of the command, and `$0` stays `bash`:
    the setvars.sh of oneAPI stops when `$0` is its own name.
    """
    if not row["setup"]:
        return command
    return ["bash", "-c", 'setup=$1; command=("${@:2}"); set --; source "$setup" && exec "${command[@]}"', "bash",
            row["setup"]] + command


def shown(row, command):
    """The command as a shell takes it, for the logs and the comment.

    >>> shown({"setup": "/opt/intel/oneapi/setvars.sh"}, ["cmake", "--build", "build/jobs/icpx", "--config", "Debug"])
    'source /opt/intel/oneapi/setvars.sh && cmake --build build/jobs/icpx --config Debug'
    """
    text = shlex.join(command)
    return "source %s && %s" % (shlex.quote(row["setup"]), text) if row["setup"] else text


def execute(command, text, log, cwd, env, append=False):
    """Run one client, its output in `log`: exit status, seconds of wall and of CPU, peak RSS, in KiB on Linux."""
    start = time.monotonic()
    with open(log, "ab" if append else "wb") as out:
        out.write(("$ %s\n" % text).encode())
        out.flush()
        try:
            process = subprocess.Popen(command, stdout=out, stderr=subprocess.STDOUT, cwd=cwd, env=env)
        except OSError as error:
            out.write(("%s\n" % error).encode())
            return {"status": 127, "wall": 0.0, "cpu": 0.0, "rss": 0}
        _, status, usage = os.wait4(process.pid, 0)
        process.returncode = os.waitstatus_to_exitcode(status)
    return {"status": process.returncode, "wall": round(time.monotonic() - start, 2),
            "cpu": round(usage.ru_utime + usage.ru_stime, 2), "rss": usage.ru_maxrss}


def lines_of(path):
    try:
        return pathlib.Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


def cause(key, name, text):
    """One cause of a failure: the key the variants are grouped by, the name shown, and its text."""
    return {"key": key, "cause": name, "text": text[:KEPT_LINES], "lines": len(text)}


def compile_causes(log, root, tree=""):
    """The compiler errors of a build log, each with the lines that follow it, once per file and line.

    The key is the file and the line, without the message, which each compiler words its own way. A file
    of the build tree of the row is named from ``<build>``, so a generated file is one cause on every row.

    >>> log = ["[1/2] Building CXX object a.o", "/src/a.cpp:16:10: error: no viable conversion",
    ...        "      |          ^~~", "/src/a.cpp:20:3: fatal error: 'y.hpp' file not found",
    ...        "[2/2] Building CXX object b.o", "/src/a.cpp:16:10: error: no viable conversion", "ninja: build stopped"]
    >>> [(one["key"], one["cause"], len(one["text"])) for one in compile_causes(log, "/src")]
    [('a.cpp:16', 'a.cpp:16: no viable conversion', 2), ('a.cpp:20', "a.cpp:20: 'y.hpp' file not found", 1)]
    >>> log = ["[ 50%] Building CXX object b.o", "/src/build/jobs/gcc/b.hpp:3:1: error: unknown type",
    ...        "gmake[2]: *** [b.o] Error 1"]
    >>> [(one["key"], len(one["text"])) for one in compile_causes(log, "/src", "build/jobs/gcc")]
    [('<build>/b.hpp:3', 1)]
    """
    found = {}
    places = [("%s/%s/" % (root, tree), "<build>/")] * bool(tree) + [(root + "/", "")]
    for index, line in enumerate(log):
        match = DIAGNOSTIC.match(line)
        if not match:
            continue
        name = match.group(1)
        for prefix, short in places:
            if name.startswith(prefix):
                name = short + name[len(prefix):]
                break
        text = [line]
        for following in log[index + 1:]:
            if DIAGNOSTIC.match(following) or BUILD_STEP.match(following):
                break
            text.append(following)
        key = "%s:%s" % (name, match.group(2))
        found.setdefault(key, cause(key, "%s: %s" % (key, match.group(3)), text))
    return list(found.values())


def configure_causes(log):
    """The errors of a configure log, each with the indented lines CMake prints under it.

    >>> log = ["-- Detecting", "CMake Error at CMakeLists.txt:12 (message):", "  The option X is gone.", "", "",
    ...        "-- Configuring incomplete, errors occurred!"]
    >>> [(one["cause"], one["text"][1:]) for one in configure_causes(log)]
    [('CMakeLists.txt:12: The option X is gone.', ['  The option X is gone.'])]
    >>> log = ["CMake Error: No preset named gxx.", "CMake Error in CMakeLists.txt:", "  No cmake_minimum_required."]
    >>> [one["cause"] for one in configure_causes(log)]
    ['No preset named gxx.', 'CMakeLists.txt: No cmake_minimum_required.']
    """
    found = []
    for index, line in enumerate(log):
        match = CMAKE_ERROR.match(line)
        if not match:
            continue
        text = [line]
        for following in log[index + 1:]:
            if following.strip() and not following.startswith(" "):
                break
            text.append(following)
        while not text[-1].strip():
            text.pop()
        message = match.group(3) or next((one.strip() for one in text[1:] if one.strip()), "")
        place = ":".join(part for part in match.group(1, 2) if part)
        name = "%s: %s" % (place, message) if place else message
        found.append(cause(name, name, text))
    return found


def test_causes(log, text_of):
    """The failed tests ctest lists at the end of its log, `text_of` giving the text of one by number and name.

    >>> log = ["50% tests passed, 2 tests failed out of 4", "", "The following tests FAILED:",
    ...        "\\t  2 - unit.os.exe (Failed)", "\\t 15 - a vector grows (Timeout)", "Errors while running CTest"]
    >>> [one["cause"] for one in test_causes(log, lambda number, name: [])]
    ['test unit.os.exe', 'test a vector grows (Timeout)']
    """
    found = []
    listed = False
    for line in log:
        match = FAILED_TEST.match(line) if listed else None
        if match:
            number, name, reason = match.groups()
            suffix = "" if reason == "Failed" else " (%s)" % reason
            found.append(cause("test %s%s" % (name, suffix), "test %s%s" % (name, suffix), text_of(number, name)))
        listed = listed or line.startswith("The following tests FAILED")
    return found


def printed(log, number):
    """The lines ctest printed under the result of one test, by its number.

    >>> log = ["1/2 Test #1: unit.os.exe ......   Passed    0.00 sec",
    ...        "2/2 MemCheck #7: unit.arch.exe ...***Failed    0.00 sec", "Valgrind: FATAL: no file", "",
    ...        "50% tests passed, 1 tests failed out of 2"]
    >>> printed(log, "7"), printed(log, "1")
    (['Valgrind: FATAL: no file'], [])
    """
    found = []
    for index, line in enumerate(log):
        match = TEST_RESULT.match(line)
        if match and match.group(1) == number:
            for following in log[index + 1:]:
                if TEST_RESULT.match(following) or re.match(r"\d+% tests passed", following):
                    break
                found.append(following)
    while found and not found[-1].strip():
        found.pop()
    return found


def junit_texts(path):
    """The output of each test of a ctest JUnit file, by the name of the test."""
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError):
        return {}
    cases = root.iter("testcase")
    return {case.get("name"): (case.findtext("system-out") or "").strip().splitlines() for case in cases}


def preset_targets(directory, name):
    """The targets of the build preset `name` of the project in `directory`, through its inherits and includes.

    ``cmake --build --preset`` would build in the binary directory of the preset, and a row builds in its own tree.
    A preset without targets, no preset of that name, or presets that do not parse give none, which builds ``all``,
    and the configure then reports the presets that do not parse.
    """
    presets, read = {}, set()

    def load(path):
        if path in read or not path.is_file():
            return
        read.add(path)
        data = json.loads(path.read_text(encoding="utf-8"))
        for preset in data.get("buildPresets", []):
            presets.setdefault(preset["name"], preset)
        for included in data.get("include", []):
            load((path.parent / included).resolve())

    try:
        for file in ("CMakePresets.json", "CMakeUserPresets.json"):
            load((pathlib.Path(directory) / file).resolve())
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return []

    def targets(one, seen):
        preset = presets.get(one)
        if preset is None or one in seen:
            return []
        if "targets" in preset:
            return [preset["targets"]] if isinstance(preset["targets"], str) else preset["targets"]
        parents = preset.get("inherits", [])
        for parent in [parents] if isinstance(parents, str) else parents:
            found = targets(parent, seen | {one})
            if found:
                return found
        return []

    return targets(name, set())


def run_row(job, row, out, root, env, server, variants):
    """One row on one token of the jobserver: a configure, then each configuration built and tested."""
    name = slug(row["name"])
    tree = "%s/%s" % (TREES, name)
    logs = out / name
    logs.mkdir(parents=True, exist_ok=True)
    cwd = root / job["directory"]
    args = shlex.split(row["args"].replace("$GITHUB_WORKSPACE", str(root)))
    configure = ([row["wrapper"]] if row["wrapper"] else []) + ["cmake", "--preset", row["preset"], "-B", tree] + args
    place = ["cd %s" % shlex.quote(job["directory"])] if job["directory"] != "." else []
    chosen = row["build-targets"].split() or preset_targets(cwd, row["preset"])

    def step(one, phase, command, log, extra=()):
        one["commands"].append(shown(row, command))
        one["phases"][phase] = execute(shell(row, command + list(extra)), shown(row, command), log, cwd, env,
                                       append=phase != "build")
        one["seconds"] = round(one["seconds"] + one["phases"][phase]["wall"], 2)
        return one["phases"][phase]["status"] == 0

    def fail(one, phase, found, log):
        one["status"] = "%s failed" % phase
        named = "%s failed in %s" % (phase, row["name"])
        one["causes"] = found or [cause(named, named, lines_of(log)[-40:])]

    with server:
        configured = execute(shell(row, configure), shown(row, configure), logs / "configure.log", cwd, env)
        for config in job["configs"]:
            log = logs / ("%s.log" % config)
            one = {"row": row["name"], "config": config, "status": "passed", "seconds": 0.0, "causes": [],
                   "commands": place + [shown(row, configure)], "phases": {"configure": configured},
                   "logs": ["%s/configure.log" % name]}
            if configured["status"] != 0:
                fail(one, "configure", configure_causes(lines_of(logs / "configure.log")), logs / "configure.log")
                variants.append(one)
                continue
            one["logs"].append("%s/%s.log" % (name, config))
            build = ["cmake", "--build", tree, "--config", config]
            if chosen:
                build += ["--target"] + chosen
            test = ["ctest", "--test-dir", tree, "-C", config]
            if row["test-targets"]:
                test += ["-R", row["test-targets"]]
            test += ["--output-on-failure", "--no-tests=error"]
            checked = job["valgrind"] or row["memcheck"] and not job["valgrind-job"]
            if not step(one, "build", build, log):
                fail(one, "build", compile_causes(lines_of(log), str(root),
                                                  os.path.normpath(os.path.join(job["directory"], tree))), log)
            elif not row["test"]:
                one["status"] = "built"
            else:
                junit = logs / ("junit-%s.xml" % config)
                plain = test + ["--timeout", str(job["test-timeout"]), "-j"]
                if not job["valgrind"] and not step(one, "test", plain, log, ["--output-junit", str(junit)]):
                    texts = junit_texts(junit)
                    fail(one, "tests", test_causes(lines_of(log), lambda _, test: texts.get(test, [])), log)
                elif checked:
                    under = test + ["--timeout", str(job["test-timeout"] * 4), "-T", "MemCheck",
                                    "--overwrite", "MemoryCheckCommandOptions=" + MEMCHECK_OPTIONS, "-j"]
                    if not step(one, "memcheck", under, log):
                        checker = cwd / tree / "Testing/Temporary"
                        fail(one, "memcheck", test_causes(lines_of(log), lambda number, _: lines_of(
                            checker / ("MemoryChecker.%s.log" % number)) or printed(lines_of(log), number)), log)
            variants.append(one)


def run(job, out, url=""):
    """The report of one job of the project in the current directory, every row at once."""
    root = pathlib.Path.cwd()
    out = pathlib.Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    slots = job["slots"] or os.cpu_count()
    variants = []
    start = time.monotonic()
    with tempfile.TemporaryDirectory() as fifo:
        server = Jobserver(os.path.join(fifo, "jobserver"), slots)
        env = dict(os.environ, MAKEFLAGS=server.flags)
        env.pop("CMAKE_BUILD_PARALLEL_LEVEL", None)
        threads = [threading.Thread(target=run_row, args=(job, row, out, root, env, server, variants))
                   for row in job["rows"]]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        os.close(server.fd)

    names = [row["name"] for row in job["rows"]]
    variants.sort(key=lambda one: (names.index(one["row"]), job["configs"].index(one["config"])))
    phases = {id(phase): phase for one in variants for phase in one["phases"].values()}.values()
    return {"job": job["name"], "slots": slots, "url": url,
            "wall": round(time.monotonic() - start, 2), "cpu": round(sum(phase["cpu"] for phase in phases), 2),
            "rss": max((phase["rss"] for phase in phases), default=0), "planned": len(names) * len(job["configs"]),
            "variants": variants}


def sound(one):
    return one["status"] in ("passed", "built")


def complete(report):
    """Whether every variant a job planned ran and is sound: a row that stops early leaves none.

    >>> complete({"planned": 2, "variants": [{"status": "passed"}]})
    False
    """
    return len(report["variants"]) == report["planned"] and all(map(sound, report["variants"]))


def grid(report):
    """The table of one job, a line per row and a column per configuration, under its tally.

    >>> report = {"job": "x86", "slots": 4, "wall": 47.2, "url": "", "planned": 4, "variants": [
    ...     {"row": "gcc", "config": "Debug", "status": "passed", "seconds": 12.4},
    ...     {"row": "gcc", "config": "Release", "status": "built", "seconds": 9},
    ...     {"row": "clang", "config": "Debug", "status": "build failed", "seconds": 3},
    ...     {"row": "clang", "config": "Release", "status": "tests failed", "seconds": 8}]}
    >>> print("\\n".join(grid(report)))
    **x86**: 2 of 4 variants pass, 47 s on 4 slots
    <BLANKLINE>
    | | Debug | Release |
    |---|---|---|
    | gcc | ✅ 12 s | ✅ built, 9 s |
    | clang | ❌ build failed | ❌ tests failed |
    """
    configs, rows = [], {}
    for one in report["variants"]:
        if one["config"] not in configs:
            configs.append(one["config"])
        mark = "❌ %s" % one["status"]
        if sound(one):
            mark = "✅ %s%.0f s" % ("built, " if one["status"] == "built" else "", one["seconds"])
        rows.setdefault(one["row"], {})[one["config"]] = mark
    name = "[%s](%s)" % (report["job"], report["url"]) if report["url"] else report["job"]
    lines = ["**%s**: %d of %d variants pass, %.0f s on %d slot%s"
             % (name, sum(sound(one) for one in report["variants"]), report["planned"], report["wall"],
                report["slots"], "" if report["slots"] == 1 else "s"),
             "", "| | " + " | ".join(configs) + " |", "|---|" + "---|" * len(configs)]
    for row, cells in rows.items():
        lines.append("| %s | %s |" % (row, " | ".join(cells.get(config, "") for config in configs)))
    return lines


def page(reports, missing=None, shown_lines=COMMENT_LINES, limit=COMMENT_LIMIT):
    """The text of a comment or of a summary: the tally, a table per job, then the failures by cause.

    `missing` gives the variants of each job without a report, which the tally counts. A cause is
    listed once, with every variant it occurs on, the text of the first one, and the commands that
    variant ran. The causes past `limit` characters are counted and left out.

    >>> failure = cause("test/a.cpp:16", "test/a.cpp:16: no viable conversion", ["a.cpp:16: error", "  int x"])
    >>> report = {"job": "x86", "slots": 4, "wall": 9, "url": "", "planned": 2, "variants": [
    ...     {"row": "clang", "config": "Debug", "status": "build failed", "seconds": 3, "causes": [failure, failure],
    ...      "commands": ["cmake --preset clang -B build/jobs/clang"]},
    ...     {"row": "clang", "config": "Release", "status": "build failed", "seconds": 3, "causes": [failure],
    ...      "commands": []}]}
    >>> text = page([report], missing={"arm": 2})
    >>> print(text[:text.index("<details>")])
    ### ❌ 0 of 4 variants pass
    <BLANKLINE>
    **x86**: 0 of 2 variants pass, 9 s on 4 slots
    <BLANKLINE>
    | | Debug | Release |
    |---|---|---|
    | clang | ❌ build failed | ❌ build failed |
    <BLANKLINE>
    **arm**: no report, the job did not end.
    <BLANKLINE>
    #### Failures
    <BLANKLINE>
    **1. `test/a.cpp:16: no viable conversion`**, on 2 of 4 variants: x86 clang Debug, x86 clang Release
    <BLANKLINE>
    <BLANKLINE>
    >>> "more causes" in page([report], limit=100)
    True
    """
    missing = missing or {}
    planned = sum(report["planned"] for report in reports) + sum(missing.values())
    variants = [(report["job"], one) for report in reports for one in report["variants"]]
    passed = sum(sound(one) for _, one in variants)
    lines = ["### %s %d of %d variants pass" % ("✅" if passed == planned else "❌", passed, planned), ""]
    for report in reports:
        lines += grid(report) + [""]
    for name in missing:
        lines += ["**%s**: no report, the job did not end." % name, ""]

    causes = {}
    for name, one in variants:
        for found in one["causes"]:
            where = "%s %s %s" % (name, one["row"], one["config"])
            causes.setdefault(found["key"], {"where": [], "first": where, "text": found, "commands": one["commands"]})
            if where not in causes[found["key"]]["where"]:
                causes[found["key"]]["where"].append(where)
    if causes:
        lines += ["#### Failures", ""]
    size = sum(len(line) + 1 for line in lines)
    ranked = sorted(causes.values(), key=lambda entry: -len(entry["where"]))
    for rank, entry in enumerate(ranked, 1):
        name = entry["text"]["cause"]
        text = [line.replace("```", "'''") for line in entry["text"]["text"][:shown_lines]]
        rest = entry["text"]["lines"] - len(text)
        section = ["**%d. `%s`**, on %d of %d variants: %s"
                   % (rank, name.replace("`", "'"), len(entry["where"]), planned, ", ".join(entry["where"])), "",
                   "<details><summary>Text and commands of %s</summary>" % entry["first"], "", "```text"] + text
        section += ["```", ""] + (["%d more lines in the log of the job." % rest, ""] if rest > 0 else [])
        section += ["```sh"] + entry["commands"] + ["```", "", "</details>", ""]
        size += sum(len(line) + 1 for line in section)
        if size > limit:
            lines += ["%d more causes, on the summary page of each job." % (len(ranked) - rank + 1), ""]
            break
        lines += section
    return "\n".join(lines)


def post(text, repository, number, api, token):
    """Write `text` on a pull request, over its comment that opens on the marker when it has one."""
    def call(method, path, body=None):
        request = urllib.request.Request("%s/repos/%s/issues/%s" % (api, repository, path), method=method,
                                         data=None if body is None else json.dumps(body).encode(),
                                         headers={"Authorization": "Bearer " + token,
                                                  "Accept": "application/vnd.github+json",
                                                  "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=60) as answer:
                return json.loads(answer.read())
        except urllib.error.HTTPError as error:
            sys.exit("%s %s: %s\n%s" % (method, request.full_url, error, error.read().decode(errors="replace")))

    index = 1
    while True:
        comments = call("GET", "%s/comments?per_page=100&page=%d" % (number, index))
        for one in comments:
            if one["body"].startswith(MARKER):
                call("PATCH", "comments/%s" % one["id"], {"body": text})
                return "rewritten"
        if len(comments) < 100:
            break
        index += 1
    call("POST", "%s/comments" % number, {"body": text})
    return "written"


def announce(report, out):
    """What GitHub reads from a job: the log of each variant as a group, and its summary."""
    for one in report["variants"]:
        print("::group::%s %s: %s" % (one["row"], one["config"], one["status"]))
        for log in one["logs"]:
            print("\n".join(lines_of(out / log)))
        print("::endgroup::")
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as summary:
        summary.write(page([report], shown_lines=KEPT_LINES, limit=SUMMARY_LIMIT) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("plan", help="print the jobs of matrix files, as the output of a step")
    one.add_argument("files", nargs="+", help="matrix files")
    one = commands.add_parser("run", help="build and test every variant of one job")
    one.add_argument("--spec", help="the job, as plan printed it")
    one.add_argument("--file", help="matrix file to take the job from")
    one.add_argument("--job", help="name of the job in that file")
    one.add_argument("--slots", type=int, help="tokens of the jobserver, the cores of the machine by default")
    one.add_argument("--out", default="build/jobs-report", help="directory of the report and the logs")
    one.add_argument("--url", default="", help="page of the job, which the comment links")
    one = commands.add_parser("comment", help="print the pull request comment from the reports of every job")
    one.add_argument("reports", nargs="+", help="directories searched for report.json")
    one.add_argument("--jobs", default="[]", help="the jobs plan printed, to name the ones without a report")
    one = commands.add_parser("post", help="write the comment on the pull request, over the one of an earlier run")
    one.add_argument("file", help="the text the command comment printed")
    one.add_argument("--pr", required=True, help="number of the pull request")
    args = parser.parse_args()

    if args.command == "plan":
        print("jobs=" + json.dumps(plan({path: read(path) for path in args.files})))
        return 0

    if args.command == "comment":
        files = [path for root in args.reports for path in sorted(pathlib.Path(root).rglob("report.json"))]
        reports = sorted((json.loads(path.read_text(encoding="utf-8")) for path in files), key=lambda one: one["job"])
        reported = [report["job"] for report in reports]
        missing = {job["name"]: len(job["rows"]) * len(job["configs"])
                   for job in json.loads(args.jobs) if job["name"] not in reported}
        print(MARKER + "\n" + page(reports, missing))
        return 0

    if args.command == "post":
        text = pathlib.Path(args.file).read_text(encoding="utf-8")
        api = os.environ.get("GITHUB_API_URL", "https://api.github.com")
        print("comment %s" % post(text, os.environ["GITHUB_REPOSITORY"], args.pr, api, os.environ["GITHUB_TOKEN"]))
        return 0

    if args.spec:
        job = json.loads(args.spec)
    else:
        if not (args.file and args.job):
            parser.error("run takes --spec, or --file and --job")
        jobs = {job["name"]: job for job in plan({args.file: read(args.file)})}
        if args.job not in jobs:
            sys.exit("%s has no job %s: %s" % (args.file, args.job, ", ".join(jobs) or "none"))
        job = jobs[args.job]
    if args.slots:
        job["slots"] = args.slots

    out = pathlib.Path(args.out).resolve()
    report = run(job, out, args.url)
    (out / "report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        announce(report, out)
    else:
        print(page([report]))
    return 0 if complete(report) else 1


if __name__ == "__main__":
    sys.exit(main())
