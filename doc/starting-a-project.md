# Starting a project {#starting-a-project}

`tools/new-project.py` generates a project from `tools/template` (a working header-only library named `sample`) and
replaces `sample` with the project name in every file and path. The project calls the **COPACABANA** functions from
its CMake files and the **COPACABANA** reusable workflows from its CI.

The `Scaffold / Project` row of the **COPACABANA** `Checks / image` check generates, configures, and builds a project
from the template on every pull request.

## Prerequisites

- Python 3.10 or later, to run the script
- git, unless `--copacabana-ref` gives the commit of **COPACABANA**
- network access, to resolve the pins with `git ls-remote` and to fetch **COPACABANA** at the first configure
- [pre-commit](https://pre-commit.com/), to install the project's hooks
- a clone of **COPACABANA**, with the script and the template under `tools/`

Run the script from the root of the clone:

```bash
git clone https://github.com/jfalcou/copacabana.git
cd copacabana
```

## Command

The script requires the project directory and the repository URL. Every other option has a default:

```bash
tools/new-project.py <directory> --remote <url> [--name <id>] [--brief <text>] [--presets <list>]
                     [--standalone | --no-standalone] [--sonar | --no-sonar] [--benchmarks | --no-benchmarks]
                     [--doi <doi>] [--copacabana-ref <sha>]
tools/new-project.py [<directory>] --config <file> [<option>...]
```

| Option | Default | Effect |
|---|---|---|
| `<directory>` | required | project directory, absent or empty |
| `--remote <url>` | required | `https` URL of the repository, which selects the CI files |
| `--name <id>` | directory name | project name, a lowercase identifier |
| `--brief <text>` | `A C++20 library` | one-line description, written to the site, the README, and most file headers |
| `--presets <list>` | `native` | comma-separated groups and presets |
| `--standalone`, `--no-standalone` | `--standalone` | the single-header target and the workflow that publishes it, or neither |
| `--sonar`, `--no-sonar` | `--no-sonar` | `sonar.yml` and `sonar-project.properties` for SonarQube Cloud (GitHub only), or neither |
| `--benchmarks`, `--no-benchmarks` | `--no-benchmarks` | the folder `benchmarks/` and its option `<NAME>_BUILD_BENCHMARKS`, or neither |
| `--doi <doi>` | none | the README's DOI badge and `CITATION.cff` |
| `--copacabana-ref <sha>` | head of `main` | full SHA of the **COPACABANA** commit written to `GIT_TAG` and to the `uses:` lines |
| `--config <file>` | none | JSON file of options |

If the directory exists and is not empty, the script stops without writing anything.

### Remote

The URL goes into the project's site, workflows, and README, so the script does not guess it.

Use an `https` URL, which the integration tests clone on a runner without an SSH key. The script drops a trailing `/`
or `.git`, because the integration tests append `.git` themselves.

The host of the URL selects the CI files the script writes:

- `github.com`:
  - the GitHub Actions workflows and the rest of `.github/`
  - in the README, the `ci.yml` badge and the link to the repository's GitHub Pages site,
    `https://<owner>.github.io/<repository>`
- a host whose name contains `gitlab`: a `.gitlab-ci.yml` that builds and runs the tests of the `gcc` and `clang`
  presets the project keeps, one job each, and no `.gitlab-ci.yml` when it keeps neither
- any other host: no CI files, which the last line of output states

### Name

The project name is the C++ namespace, the CMake target name, and the option prefix. It must be a lowercase letter
followed by lowercase letters, digits, or underscores, at most 50 characters in all.
Without `--name`, the script uses the name of the directory, or of the current directory for `.`.

The 50-character limit keeps a line such as `<id>::<id>` within the 120 columns the CMake hooks allow. A shorter
name can still produce CMake lines that are too long. The script wraps them when `cmake-format` is on the `PATH`.
Otherwise, the first `pre-commit run` wraps them and fails, and the second run passes once the changes are staged.

### Presets

Each value of `--presets` is a group or a single preset from the
[presets of a new project](@ref presets). Any other name is an error, and the script writes nothing. A selected preset
also selects the presets it inherits from.

The selection determines the files and jobs the script writes:

- `CMakePresets.json`: the selected presets and every hidden preset.
- Matrix rows and toolchain files: only for the selected presets. A matrix file without rows is not written, and
  neither is the `ci.yml` job or the `macos.yml` workflow that reads it.
- A script that a toolchain file or a matrix row uses, such as `run_wasm.sh`: written with that file.
- The `ci.yml` job that calls `sanitizers.yml`: only with both `gcc-sanitize` and `clang-sanitize`.
- The job that calls `coverage.yml`, and the coverage report of the site: only with `gcc-coverage`.
- `compile-cost.yml`: only with `clang-compile-cost`.

### Pins

`--copacabana-ref` takes the full SHA (40 lowercase hexadecimal digits) of the **COPACABANA** commit to use.
The script writes this SHA, without a tag comment, into every `uses:` line of a reusable workflow and into the
`GIT_TAG` of `CPMAddPackage(NAME COPACABANA ...)` in `cmake/dependencies.cmake`.
Next to the SHA, the script writes the last release of **COPACABANA**, read from its changelog, as `VERSION`.

Without the option, the script runs `git ls-remote` with a 60-second timeout to resolve the head of `main`. If that
fails, the script prints a warning on stderr and writes the `HEAD` of the **COPACABANA** clone it runs from into both
pins. Outside a clone, or without git, it stops with an error. If that `HEAD` is not on GitHub, neither CPM nor the
workflows can fetch it.

### Configuration file

A configuration file is a JSON object keyed by option name, `directory` included. `presets` is an array, and
`standalone` and `sonar` are `true` or `false`. A relative `directory` is resolved against the current directory.
Command-line options override the file, and an unknown key is an error.

## Examples

A project on GitHub, with the native presets and the standalone header:

```bash
tools/new-project.py ~/dev/mylib --remote https://github.com/owner/mylib --brief "A matrix library"
```

A project on a GitLab host, with the cross-compilation presets and without the standalone header:

```bash
tools/new-project.py ~/dev/mylib --remote https://gitlab.example.org/team/mylib --presets cross --no-standalone
```

A project named `mylib` in the directory `mylib-repo`, with the native presets and `nvcc`:

```bash
tools/new-project.py ~/dev/mylib-repo --name mylib --remote https://github.com/owner/mylib --presets native,nvcc
```

The GitLab project above, from a configuration file `mylib.json`:

```json
{ "name": "mylib", "remote": "https://gitlab.example.org/team/mylib", "standalone": false, "presets": ["cross"] }
```

```bash
tools/new-project.py ~/dev/mylib --config mylib.json
```

## Files of a new project

Besides the CI files, the issue templates, and the hook settings, a project named `mylib` contains:

```
README.md                    the repository's front page
CITATION.cff                 the citation of the project, with --doi
CMakeLists.txt               options, install, pages, and standalone header, with the COPACABANA functions
CMakePresets.json            the selected presets
CONTRIBUTING.md              the contribution guide, on GitHub
benchmarks/                  the runtime and compile-time benchmarks, with --benchmarks
cmake/compiler.cmake         the target mylib_tests: C++20, -Werror and the warnings, include/ and test/
cmake/dependencies.cmake     the package pins, COPACABANA first
doc/Doxyfile                 the project's Doxygen settings
doc/background.md            the explanations behind the design, under Rationale
doc/bibliography.md          the references the pages cite, under Rationale
doc/card.png                 the image of a link to the site, on GitHub
doc/changelog.md             the changes of each release, under Informations
doc/contributing.md          the contribution guide, under Developer Documentation, on GitHub
doc/developer.hpp            the groups for a contributor, under Reference API
doc/glossary.md              the terms of the library, under Informations
doc/head.html                the tags of that link, on GitHub
doc/index.hpp                the site's main page, with the sections of the README
doc/layout.xml               the navigation of the site, and the layout of its pages
doc/license.md               the license, under Informations
doc/logo.svg                 a placeholder logo, shown by the site and the README
doc/mylib.bib                the BibTeX file of the bibliography
doc/reference.hpp            the groups of the user-level API, under Reference API
doc/setup.md                 the installation page, under Getting Started
doc/testing.md               the build and run of the tests, under Developer Documentation
doc/tutorial.md              the first use of the library, under Getting Started
include/mylib/mylib.hpp      the library header, with a model concept, class, and function
include/mylib/version.hpp    mylib::version and mylib::codename
test/CMakeLists.txt          one test per source of test/unit/, test/doc/, and test/failure/, linked to mylib_tests
test/unit/                   the units of the header
test/doc/                    the examples of the main page and of the reference entries
test/failure/                the programs that must not compile, with the diagnostics they expect
test/integration/            the consumers of the integration tests, and the source they compile
```

The **COPACABANA** functions that `CMakeLists.txt` calls build the project's [test targets](@ref project-anatomy-targets)
and [install tree](@ref project-anatomy-install). A header added under `include/mylib/` is installed with the others, and
a source added under `test/unit/`, `test/doc/`, or `test/failure/` becomes a test at the next build.

The version appears twice: `0.1.0` in `copa_project_version` in `CMakeLists.txt`, and its major and minor numbers in
`mylib::version`. A release updates both.

## Continuous integration of a GitHub project

For a repository on GitHub, the script writes up to seven workflows in `.github/workflows/`:

| Workflow | Trigger | Jobs |
|---|---|---|
| `ci.yml` | pull request to `main`, nightly schedule, dispatch | the required checks, then the platform matrices |
| `compile-cost.yml` | push to `main`, pull request to `main` | the [compile cost workflow](@ref compile-cost-workflow), with `clang-compile-cost` |
| `documentation.yml` | push to `main`, pull request to `main`, dispatch | the [documentation workflow](@ref documentation-workflow), and the coverage report with `gcc-coverage` |
| `integration.yml` | push to `main` | the [integration tests](@ref integration-workflow), and the `external-dependencies` job for [dependencies from the environment](@ref project-anatomy-dependencies) |
| `macos.yml` | push to `main`, dispatch | the [matrix workflow](@ref matrix-workflow), with `.github/matrices/macos.yml` |
| `package-standalone.yml` | push to `main`, dispatch | the [standalone publisher](@ref standalone-workflow), left out by `--no-standalone` |
| `sonar.yml` | push to `main`, pull request to `main` | the [analysis](@ref sonar-workflow), only with `--sonar` |

`ci.yml` runs these jobs:

- `Meta Checks`: the [pre-commit checks](@ref precommit-workflow)
- `Standalone Generation`: a job defined in `ci.yml` rather than in a reusable workflow, which generates the single
  header and compiles a source against it
- `Sanitizers`: the [sanitizers](@ref sanitizers-workflow)
- `Coverage`: the [coverage workflow](@ref coverage-workflow). No other job waits for it.
- `Linux` and `Windows`: one [matrix workflow](@ref matrix-workflow) call each, for `linux.yml` and `windows.yml` in
  `.github/matrices/`

The matrices start once `Meta Checks`, `Standalone Generation`, and `Sanitizers` pass.

A row can reuse a preset with another compiler. The `gcc16` row of `.github/matrices/linux.yml` passes
`args: "-DCMAKE_CXX_COMPILER=g++-16"` to the `gcc` preset.

With `.github/dependabot.yml`, Dependabot opens one grouped pull request a week for the workflow actions and one for
the pre-commit hooks. Update both **COPACABANA** pins by hand: Dependabot ignores `jfalcou/*` in `uses:` lines, and no
[Dependabot](https://docs.github.com/en/code-security/dependabot/working-with-dependabot/dependabot-options-reference)
ecosystem reads `CPMAddPackage`.

With `--sonar`, the script ends by printing the SonarQube Cloud steps to complete before the first analysis:

- Import the repository as a project.
- Enable the Secretless analysis for GitHub Actions in the organization settings.
- Turn off the Automatic Analysis of the project.

## First steps

The script does not create a git repository. Make the first commit and push as below, then configure the GitHub
repository.

### First commit

`pre-commit install` needs a git repository, so run `git init` first. The hooks then run on every commit. A commit
made without the hooks still goes through `Meta Checks` in CI, which fails if a hook would change a file.

When a hook rewrites a file, for example to wrap a long CMake line without `cmake-format`, `pre-commit run` fails. Stage
the rewritten files again before the commit:

```bash
cd ~/dev/mylib
git init -b main
pre-commit install
git add -A
pre-commit run --all-files
git add -A
git commit -m "Initial commit"
```

Once the git repository exists, and until pre-commit and its hook are installed, every configure prints a warning
banner. Set the environment variable `CI` or pass `-DMYLIB_QUIET=ON` to silence it.

### First push

Create an empty GitHub repository at the `--remote` URL, without a README or a license
([Creating a new repository](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-new-repository)).

The first push to `main` starts `package-standalone.yml`, which commits to the `standalone` branch and fails if that
branch does not exist. Push an empty `standalone` branch first, from an orphan checkout.

That branch has no `.pre-commit-config.yaml`, so the hook rejects its commit unless `PRE_COMMIT_ALLOW_NO_CONFIG` is
set. Then switch back to `main` and push it. With `--no-standalone`, run only
the first and the last of these commands:

```bash
git remote add origin https://github.com/owner/mylib.git
git checkout --orphan standalone
git rm -rf --quiet .
PRE_COMMIT_ALLOW_NO_CONFIG=1 git commit --allow-empty -m "Standalone header"
git push origin standalone
git checkout main
git push -u origin main
```

### Pull requests

After the first push, make every change through a pull request. `ci.yml` runs on pull requests, nightly, and on a
manual dispatch, never on a push to `main`.

### Pages

Once `documentation.yml` has run on `main` and created the `gh-pages` branch, enable GitHub Pages with `gh-pages` as
its [source](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site).

### Ruleset

Add a
[ruleset](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository)
on `main` that requires pull requests and these status checks:

- `Meta Checks / Pre-commit`
- `Standalone Generation`, unless `--no-standalone`
- `Sanitizers / gcc (ASan+UBSan)` and `Sanitizers / clang (ASan+UBSan)`, when both sanitizer presets are selected
- one check per row and configuration of the Linux and Windows matrices, named
  `<platform> / <row> (<configuration>)`, such as `Linux / gcc (Debug)` and `Linux / gcc (Release)`

When an earlier check fails, the matrix jobs are skipped, and GitHub counts a skipped
[required status check](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks)
as passed. Require the checks that run before the matrices as well as the matrix rows. `Coverage` can stay out of the
ruleset, since no other job waits for it.

`integration.yml` and `macos.yml` never run on a pull request, so a ruleset that requires one of their checks, such as
`integration / cpm` or `MacOS / clang (Debug)`, blocks every merge.

Renaming a job or a row changes these names, and a ruleset that still requires an old name
[blocks the merge](@ref troubleshooting-ruleset).

### Card

A project on GitHub has the `head.html` and the [card](@ref cards-and-unfurling) that a link to its site unfurls
into. The scaffolder draws the card with the project's logo and name, and converts it to `doc/card.png` with
`rsvg-convert`, `resvg`, or `inkscape`. Without any of them, it writes `doc/card.svg` and prints the commands that
convert it and copy it to the site.

### New pins

To upgrade **COPACABANA**, move both pins to the new commit in one pull request, so that the project's CI tests that
commit before the merge.
