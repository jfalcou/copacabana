#!/usr/bin/env python3
##======================================================================================================================
##  SPDX-FileCopyrightText: Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
"""Run tools/new-project.py and check the files it writes.

The default scaffold is configured and built. The pruning is checked on one scaffold per case:

- `gcc,clang` without the standalone
- a derived preset, an unknown preset, `cuda`
- the Sonar analysis, on GitHub and on GitLab
- `clang,wasm` on a GitLab remote, a remote ending in .git
- a 51-character name, `.` as directory

  python3 test/scaffolder.py <copacabana source directory>
"""
import json
import os
import pathlib
import re
import sys
import tempfile

from checks import cli, expect, report, run

## The commit both pins of a scaffold name, fixed here so that the check reads no remote and no git: a CI container
## refuses git on a checkout owned by another user, and the configures below take copacabana from the checkout anyway.
PIN = "0123456789abcdef0123456789abcdef01234567"


def scaffold(root, where, *options, remote="https://github.com/someone/mylib"):
    return run(sys.executable, "tools/new-project.py", where, "--brief", "A scaffolded library",
               "--remote", remote, "--copacabana-ref", PIN, *options, cwd=root)


def pins(project):
    """Every commit at which a project pins copacabana."""
    found = set()
    for path in pathlib.Path(project).rglob("*"):
        if path.is_file() and path.suffix in (".yml", ".yaml", ".cmake"):
            text = path.read_text(encoding="utf-8")
            found |= set(re.findall(r"jfalcou/copacabana/\S+@(\S+)", text))
            found |= set(re.findall(r"NAME COPACABANA\s[^)]*GIT_TAG\s+(\S+)\)", text))
            found |= set(re.findall(r"repo: https://github\.com/jfalcou/copacabana\n\s*rev: (\S+)", text))
    return found


def without_banner(project):
    """The files of a project that take a comment and have no license banner."""
    exempt = (".md", ".json", ".nojekyll", ".png", "card.svg")
    files = (path for path in pathlib.Path(project).rglob("*")
             if path.is_file() and not path.name.endswith(exempt) and path.parent.name != "LICENSES")
    return sorted(str(path.relative_to(project)) for path in files
                  if path.name != "CPM.cmake" and "SPDX-License-Identifier" not in path.read_text(encoding="utf-8"))


def included_default(root, project, where):
    """The value of MYLIB_BUILD_TEST in the cache of a project that includes mylib."""
    where.mkdir()
    (where / "CMakeLists.txt").write_text("cmake_minimum_required(VERSION 3.24)\nproject(consumer LANGUAGES CXX)\n"
                                          f"add_subdirectory({project} mylib)\n", encoding="utf-8")
    out = run("cmake", "-S", str(where), "-B", str(where / "build"), "-G", "Ninja", f"-DCPM_COPACABANA_SOURCE={root}")
    expect("a project that includes it configures", out.returncode == 0, out.stderr[-300:])
    cache = (where / "build/CMakeCache.txt").read_text(encoding="utf-8")
    return re.findall(r"^MYLIB_BUILD_TEST:BOOL=(.*)$", cache, re.M)


def sonar(root, tmp, full):
    """The files of the Sonar analysis, written on GitHub with --sonar alone."""
    files = (".github/workflows/sonar.yml", "sonar-project.properties")
    expect("no file of the Sonar analysis is written by default",
           not any(pathlib.Path(full, f).exists() for f in files))

    project = pathlib.Path(tmp, "analyzed")
    out = scaffold(root, str(project), "--name", "analyzed", "--sonar")
    expect("--sonar writes the workflow of the analysis and its settings",
           out.returncode == 0 and all((project / f).is_file() for f in files), out.stderr[-300:])
    expect("--sonar prints the steps left on SonarQube Cloud", "turn off Automatic Analysis" in out.stdout, out.stdout)
    out = run(sys.executable, "test/scaffolded-workflows.py", str(project), cwd=root)
    expect("the workflow of the analysis calls one of copacabana", out.returncode == 0
           and "sonar.yml calls sonar.yml" in out.stdout, out.stdout[-400:])

    refused = pathlib.Path(tmp, "refused")
    out = scaffold(root, str(refused), "--name", "refused", "--sonar", remote="https://gitlab.example.org/team/refused")
    expect("--sonar is refused outside GitHub and leaves no directory",
           out.returncode != 0 and not refused.exists(), out.stdout[-300:])


def benchmarks(root, tmp, full):
    """The benchmark sources and their CMake option, written only with --benchmarks."""
    files = ("benchmarks/CMakeLists.txt", "benchmarks/runtime/clamp.cpp", "benchmarks/compile-time/clamp.cpp")
    lists = pathlib.Path(full, "CMakeLists.txt").read_text(encoding="utf-8")
    expect("no benchmark and no benchmark option are written by default",
           not pathlib.Path(full, "benchmarks").exists() and "BUILD_BENCHMARKS" not in lists)

    project = pathlib.Path(tmp, "measured")
    out = scaffold(root, str(project), "--name", "measured", "--benchmarks")
    expect("--benchmarks writes the runtime and compile-time benchmarks",
           out.returncode == 0 and all((project / f).is_file() for f in files), out.stderr[-300:])
    lists = (project / "CMakeLists.txt").read_text(encoding="utf-8")
    dependencies = (project / "cmake/dependencies.cmake").read_text(encoding="utf-8")
    expect("--benchmarks declares MEASURED_BUILD_BENCHMARKS and the TTS package",
           "copa_add_option(MEASURED_BUILD_BENCHMARKS" in lists and "TTS_BENCHMARKS ON" in dependencies,
           lists[-600:])


def main(root: str = ".") -> int:
    root = pathlib.Path(root).resolve()

    with tempfile.TemporaryDirectory() as tmp:
        full, narrow = str(pathlib.Path(tmp, "mylib")), str(pathlib.Path(tmp, "narrow"))

        out = scaffold(root, full, "--name", "mylib")
        expect("the scaffolder writes a whole project", out.returncode == 0, out.stderr[-300:])
        missing = without_banner(full)
        expect("every file that takes a comment has the license banner", not missing, missing)
        written = [str(path.relative_to(full)) for path in pathlib.Path(full).rglob("*") if path.is_file()]
        out = run(sys.executable, str(root / "tools/banner.py"), *written, cwd=full)
        expect("each banner is the one of the REUSE.toml of the project, whose holder is the project",
               out.returncode == 0 and 'SPDX-FileCopyrightText = "MYLIB Project Contributors"'
               in pathlib.Path(full, "REUSE.toml").read_text(encoding="utf-8"), out.stdout[-600:])
        readme = pathlib.Path(full, "README.md").read_text(encoding="utf-8")
        expect("a GitHub project's README links its site and shows the ci.yml badge",
               "(https://someone.github.io/mylib)" in readme
               and "https://github.com/someone/mylib/actions/workflows/ci.yml/badge.svg" in readme
               and "@if" not in readme, readme[:600])
        expect("a GitHub project's README links the installation page of its site",
               "(https://someone.github.io/mylib/setup.html#setup-fetchcontent)" in readme, readme[:600])
        expect("a GitHub project's README has its test badges on a line, then its release, license, and Discord",
               re.search(r"\[!\[Integration\].*\n\[!\[Coverage\].*\n\[!\[CI\].*\n\n\[!\[Release\].*someone/mylib"
                         r".*\n\[!\[License\].*\n\[!\[Discord\]", readme) is not None, readme[:1200])
        expect("a project without a DOI has no DOI badge", "DOI" not in readme, readme[:1200])
        head = pathlib.Path(full, "doc/head.html").read_text(encoding="utf-8")
        expect("a GitHub project's head.html points the card tags at its site",
               '"https://someone.github.io/mylib/card.png"' in head and "MYLIB - A scaffolded library" in head,
               head[:600])
        doxyfile = pathlib.Path(full, "doc/Doxyfile").read_text(encoding="utf-8")
        png, svg = pathlib.Path(full, "doc/card.png").exists(), pathlib.Path(full, "doc/card.svg").exists()
        expect("a GitHub project gets its card, a PNG the Doxyfile copies or an SVG to convert",
               (png and not svg and "+= card.png" in doxyfile) or (svg and not png and "card.png" not in doxyfile),
               (png, svg, doxyfile[-200:]))
        layout = pathlib.Path(full, "doc/layout.xml").read_text(encoding="utf-8")
        sections = ["Getting Started", "Reference API", "Developer Documentation", "Rationale", "Informations"]
        expect("the Doxygen layout of a project lists the sections of the site, its groups as User "
               "Documentation and its concepts as Concepts, and titles its subgroups Components",
               re.findall(r'type="usergroup" visible="yes" title="([^"]+)"', layout) == sections
               and 'url="@ref mylib_intervals"' in layout and 'type="topics" visible="yes" title="User Documentation"'
               in layout and 'type="concepts" visible="yes" title="Concepts"' in layout
               and "mylib_extension" not in layout and 'title="Components"' in layout, layout[:900])
        expect("a project's bibliography links its BibTeX file, which the Doxyfile publishes",
               "](mylib.bib)" in pathlib.Path(full, "doc/bibliography.md").read_text(encoding="utf-8")
               and "+= mylib.bib" in doxyfile and pathlib.Path(full, "doc/mylib.bib").is_file())
        setup = pathlib.Path(full, "doc/setup.md").read_text(encoding="utf-8")
        expect("the installation page of a project with the standalone header gives the single header",
               "{#setup-standalone}" in setup and "@if" not in setup, setup[:600])
        guide = pathlib.Path(full, "CONTRIBUTING.md").read_text(encoding="utf-8")
        expect("a GitHub project's contribution guide links its repository, and marks the part its site shows",
               "https://github.com/someone/mylib/blob/main/LICENSE.md" in guide and "@repository@" not in guide
               and guide.count("<!-- [contributing] -->") == 2, guide[:600])
        bug = pathlib.Path(full, ".github/ISSUE_TEMPLATE/bug_report.md").read_text(encoding="utf-8")
        expect("the bug report keeps its prose", "A code example exhibiting" in bug and "mylib exhibiting" not in bug)

        workflows = pathlib.Path(full, ".github/workflows")
        macos = (workflows / "macos.yml").read_text(encoding="utf-8")
        triggers = macos.split("\non:\n", 1)[-1].split("\nconcurrency:", 1)[0]
        expect("the macOS matrix runs on a push to main and by hand, outside ci.yml",
               re.findall(r"^  (\w+):", triggers, re.M) == ["push", "workflow_dispatch"]
               and "matrices/macos.yml" in macos
               and "matrices/macos.yml" not in (workflows / "ci.yml").read_text(encoding="utf-8"), macos[-600:])

        out = run("cmake", "-S", full, "-B", f"{full}/build", "-G", "Ninja",
                  f"-DCPM_COPACABANA_SOURCE={root}", "-DMYLIB_BUILD_DOCUMENTATION=ON")
        expect("what it wrote configures", out.returncode == 0, out.stderr[-300:])
        dart = pathlib.Path(full, "build/DartConfiguration.tcl")
        expect("what it wrote configures the memory check of ctest",
               dart.is_file() and "MemoryCheckCommand:" in dart.read_text(encoding="utf-8"))

        out = run("cmake", "--build", f"{full}/build", "--target", "mylib-test", "mylib-doxygen", "--parallel", "2")
        expect("what it declares builds", out.returncode == 0, out.stderr[-300:])
        expect("its documentation builds without a Doxygen warning", "warning:" not in out.stdout + out.stderr,
               [line for line in (out.stdout + out.stderr).splitlines() if "warning:" in line][:5])
        site = pathlib.Path(full, "build/doc")
        expect("its site has a page per section of the navigation, and the BibTeX file",
               all((site / page).is_file() for page in
                   ("tutorial.html", "group__mylib__intervals.html", "group__mylib__clamp.html",
                    "structmylib_1_1interval.html", "conceptmylib_1_1ordered.html", "group__mylib__configuration.html",
                    "group__mylib__extension.html", "testing.html", "contributing.html",
                    "background.html", "bibliography.html", "glossary.html", "changelog.html", "license.html",
                    "mylib.bib")))
        parsed = len(re.findall(r"^(Parsing file |Reading .+\.\.\.$)", out.stdout, flags=re.M))
        documentation = pathlib.Path(full, ".github/workflows/documentation.yml").read_text(encoding="utf-8")
        floor = re.search(r"min-parsed-files: (\d+)", documentation)
        expect("Doxygen parses as many files as its documentation workflow expects",
               parsed >= (int(floor.group(1)) if floor else 10), f"{parsed} parsed, {floor and floor.group(0)}")

        tests = included_default(root, full, pathlib.Path(tmp, "consumer"))
        expect("its tests are off by default in a project that includes it", tests == ["OFF"], tests)

        sonar(root, tmp, full)
        benchmarks(root, tmp, full)

        out = scaffold(root, narrow, "--name", "narrow", "--presets", "gcc,clang", "--no-standalone",
                       "--doi", "10.5281/zenodo.123")
        expect("the scaffolder writes a narrower one", out.returncode == 0, out.stderr[-300:])
        readme = pathlib.Path(narrow, "README.md").read_text(encoding="utf-8")
        expect("a project with a DOI shows it as a badge after its license",
               "[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.123-blue?style=plastic)]"
               "(https://doi.org/10.5281/zenodo.123)" in readme
               and readme.index("[![License]") < readme.index("[![DOI]"),
               readme[:1200])
        citation = pathlib.Path(narrow, "CITATION.cff")
        cited = citation.read_text(encoding="utf-8") if citation.is_file() else ""
        expect("a project with a DOI has a citation file that names it, its title, and its repository",
               'doi: "10.5281/zenodo.123"' in cited and 'title: "NARROW"' in cited
               and "repository-code: " in cited and "@" not in cited,
               cited)
        expect("a project without a DOI has no citation file", not pathlib.Path(full, "CITATION.cff").exists())
        setup = pathlib.Path(narrow, "doc/setup.md").read_text(encoding="utf-8")
        expect("the installation page of a project without the standalone header leaves it out",
               "standalone" not in setup and "@if" not in setup, setup[:600])

        out = run(sys.executable, "test/scaffolded-workflows.py", narrow, cwd=root)
        expect("its workflows call only what it has", out.returncode == 0, out.stdout[-400:])

        for gone in (".github/matrices/windows.yml", ".github/matrices/macos.yml", ".github/workflows/macos.yml",
                     ".github/workflows/package-standalone.yml"):
            expect(f"what it left out is absent: {gone}", not pathlib.Path(narrow, gone).exists())

        ## Three rows survive out of eleven, gcc16 building with the gcc preset: a matrix keeps its file while one
        ## preset holds, not its every row.
        linux = pathlib.Path(narrow, ".github/matrices/linux.yml").read_text(encoding="utf-8")
        expect("the linux matrix keeps the three rows of its two presets", linux.count("- {") == 3, linux[-400:])
        expect("the gcc16 row sets g++-16 as the compiler of the gcc preset",
               'args: "-DCMAKE_CXX_COMPILER=g++-16"' in linux, linux[-400:])

        presets = json.loads(pathlib.Path(narrow, "CMakePresets.json").read_text(encoding="utf-8"))
        compilers = {p["name"]: p for p in presets["configurePresets"] if p["name"] in ("gcc", "clang")}
        expect("the gcc and clang presets name their compiler rather than a toolchain file",
               all("toolchainFile" not in p and p.get("cacheVariables", {}).get("CMAKE_CXX_COMPILER")
                   for p in compilers.values()) and len(compilers) == 2, compilers)

        ci_text = pathlib.Path(narrow, ".github/workflows/ci.yml").read_text(encoding="utf-8")
        expect("the banners of the removed jobs are removed, and the banner of the matrix job stays",
               "## Sanitizers" not in ci_text and "## Coverage report" not in ci_text
               and re.search(r"## Unit Tests.*\n.*\n  linux-tests:", ci_text), ci_text[-600:])

        ## The shared sanitizer and coverage workflows build with presets the narrow project left out.
        ci = pathlib.Path(narrow, ".github/workflows/ci.yml").read_text(encoding="utf-8")
        expect("its CI calls no shared workflow needing a preset it lacks",
               "sanitizers.yml" not in ci and "coverage.yml" not in ci, ci[-400:])
        documentation = pathlib.Path(narrow, ".github/workflows/documentation.yml").read_text(encoding="utf-8")
        expect("its documentation builds no coverage", "coverage: false" in documentation)

        expect("every pin of copacabana names one commit, the one asked for", pins(narrow) == {PIN}, pins(narrow))
        version = re.search(r"^# Version ([0-9][0-9.]*)", (root / "doc/changelog.md").read_text(encoding="utf-8"), re.M)
        dependencies = pathlib.Path(narrow, "cmake/dependencies.cmake").read_text(encoding="utf-8")
        declared = rf"NAME COPACABANA\s[^)]*VERSION {re.escape(version.group(1))}\s+GIT_TAG {PIN}\)"
        expect("the fetch of copacabana declares its last release as its version",
               re.search(declared, dependencies), dependencies[-400:])
        integration = pathlib.Path(narrow, ".github/workflows/integration.yml").read_text(encoding="utf-8")
        reader = re.search(r"copa=\$\((.+?)\)\n\s*test -n", integration, re.S)
        out = run("bash", "-c", reader.group(1) if reader else "false", cwd=narrow)
        expect("the external-dependencies job reads the copacabana pin from cmake/dependencies.cmake",
               out.stdout.strip() == PIN, (out.stdout + out.stderr)[-300:])

        derived = str(pathlib.Path(tmp, "derived"))
        out = scaffold(root, derived, "--name", "derived", "--presets", "gcc-sanitize,clang-compile-cost")
        listed = run("cmake", "--list-presets", cwd=derived)
        expect("a derived preset keeps the presets it inherits from",
               out.returncode == 0 and listed.returncode == 0, (out.stderr + listed.stderr)[-300:])

        ## No matrix file is written for cuda alone.
        cuda = str(pathlib.Path(tmp, "cuda"))
        scaffold(root, cuda, "--name", "cuda", "--presets", "cuda")
        out = run(sys.executable, "test/scaffolded-workflows.py", cuda, cwd=root)
        expect("scaffolded-workflows.py passes on a project without a matrix", out.returncode == 0, out.stdout[-400:])

        typo = pathlib.Path(tmp, "typo")
        out = scaffold(root, str(typo), "--name", "typo", "--presets", "gcc,gc")
        expect("an unknown preset stops the scaffold and leaves no directory",
               out.returncode != 0 and not typo.exists(), out.stderr[-300:])

        ## A project hosted elsewhere than GitHub keeps the runner its wasm toolchain names, and drops the one of a
        ## preset it left out.
        runner = pathlib.Path(tmp, "runner").resolve()
        out = scaffold(root, str(runner), "--name", "runner", "--presets", "clang,wasm",
                       remote="https://gitlab.example.org/team/runner")
        toolchains = runner / "test/toolchain"
        command = re.search(r"CMAKE_CROSSCOMPILING_CMD \$\{CMAKE_CURRENT_LIST_DIR\}/(\S+)\)",
                            (toolchains / "clang.wasm.cmake").read_text(encoding="utf-8"))
        script = toolchains / command.group(1) if command else toolchains / "missing"
        expect("the wasm toolchain runs its tests through a script that is written, executable",
               out.returncode == 0 and script.is_file() and os.access(script, os.X_OK), (out.stderr[-300:], script))
        expect("the runner of a preset left out is not written", not (toolchains / "run_rvv128.sh").exists())
        expect("nothing of GitHub's is written",
               not (runner / ".github").exists() and not (runner / "doc/head.html").exists()
               and not any((runner / "doc").glob("card.*")) and not (runner / "CONTRIBUTING.md").exists()
               and not (runner / "doc/contributing.md").exists())
        site_files = [(runner / f"doc/{name}").read_text(encoding="utf-8") for name in ("layout.xml", "Doxyfile")]
        expect("the site of a project hosted elsewhere has no contribution guide",
               all("contributing" not in text.lower() for text in site_files), site_files[0][:600])
        readme = (runner / "README.md").read_text(encoding="utf-8")
        expect("a project hosted elsewhere has no GitHub Pages link and no workflow badge in its README",
               "team.github.io" not in readme and "badge.svg" not in readme and "@if" not in readme, readme[:600])
        expect("a project hosted elsewhere links its installation page in the repository",
               "(doc/setup.md)" in readme, readme[:600])
        pipeline = (runner / ".gitlab-ci.yml").read_text(encoding="utf-8")
        expect("the GitLab pipeline has the job of the clang preset alone",
               "PRESET: clang" in pipeline and "PRESET: gcc" not in pipeline, pipeline[-300:])

        cross = pathlib.Path(tmp, "cross")
        out = scaffold(root, str(cross), "--name", "cross", "--presets", "cross",
                       remote="https://gitlab.example.org/team/cross")
        expect("without the gcc and clang presets, no GitLab pipeline is written",
               out.returncode == 0 and not (cross / ".gitlab-ci.yml").exists(), out.stderr[-300:])

        cpm_test = runner / "test/integration/cpm-test"
        included = re.search(r"include\(\$\{CMAKE_CURRENT_LIST_DIR\}/(\S+)\)",
                             (cpm_test / "CMakeLists.txt").read_text(encoding="utf-8"))
        expect("the CPM test includes the CPM of the project, its one copy",
               included is not None and (cpm_test / included.group(1)).resolve() == runner / "cmake/CPM.cmake"
               and not (cpm_test / "cpm.cmake").exists(), included)

        dotgit = str(pathlib.Path(tmp, "dotgit"))
        scaffold(root, dotgit, "--name", "dotgit", remote="https://github.com/someone/dotgit.git/")
        fetch = pathlib.Path(dotgit, "test/integration/fetch-test/CMakeLists.txt").read_text(encoding="utf-8")
        expect("a remote ending in .git is cloned once with it",
               "dotgit.git.git" not in fetch and "dotgit.git" in fetch)

        empty = pathlib.Path(tmp, "empty-path")
        empty.mkdir()
        nogit = {**os.environ, "PATH": str(empty)}
        out = run(sys.executable, "tools/new-project.py", str(pathlib.Path(tmp, "nogit")), "--remote",
                  "https://github.com/someone/nogit", "--copacabana-ref", PIN, cwd=root, env=nogit)
        expect("the scaffolder writes a project without git, given --copacabana-ref",
               out.returncode == 0 and pathlib.Path(tmp, "nogit/CMakeLists.txt").is_file(), out.stderr[-300:])
        out = run(sys.executable, "tools/new-project.py", str(pathlib.Path(tmp, "nogitref")), "--remote",
                  "https://github.com/someone/nogitref", cwd=root, env=nogit)
        expect("without git and --copacabana-ref, the scaffolder asks for the option, without a traceback",
               out.returncode != 0 and "--copacabana-ref" in out.stderr and "Traceback" not in out.stderr,
               out.stderr[-300:])

        longer = "a" * 51
        out = scaffold(root, str(pathlib.Path(tmp, longer)), "--name", longer)
        expect("the scaffolder exits with an error on a name of 51 characters, and writes nothing", out.returncode != 0
               and not pathlib.Path(tmp, longer).exists(), out.stderr[-300:])

        ## Run from inside the empty target directory, with `.` as directory.
        here = pathlib.Path(tmp, "here")
        here.mkdir()
        before = os.stat(here).st_ino
        out = run(sys.executable, str(root / "tools/new-project.py"), ".", "--brief", "A scaffolded library",
                  "--remote", "https://github.com/someone/here", "--copacabana-ref", PIN, cwd=here)
        expect("the project is written into the current directory, whose inode is unchanged",
               out.returncode == 0 and (here / "CMakeLists.txt").is_file() and os.stat(here).st_ino == before,
               out.stderr[-300:])
        expect("no partial directory is left behind", not list(pathlib.Path(tmp).glob(".*partial")))

    return report("What the scaffolder writes")


if __name__ == "__main__":
    cli(main)
