# Reusable workflows {#reusable-workflows}

The reusable GitHub workflows of **COPACABANA** run CI for C++ libraries.

A job of a project's workflow calls one with `uses:`, and that workflow sets the triggers.

| Workflow | Effect |
|---|---|
| [`documentation.yml`](@ref documentation-workflow) | builds and deploys the Doxygen site after a push, and reports its warnings for a pull request |
| [`sonar.yml`](@ref sonar-workflow) | analyzes the project on SonarQube Cloud |
| [`matrix.yml`](@ref matrix-workflow) | runs a platform matrix whose rows come from a project file |
| [`architectures.yml`](@ref architectures-workflow) | runs the rows of platform matrices with one job per architecture |
| [`architectures-comment.yml`](@ref architectures-workflow) | posts the comment of `architectures.yml` on a pull request from a fork |
| [`integration.yml`](@ref integration-workflow) | builds and tests a consumer of the installed project, one that fetches it with `FetchContent`, and one that fetches it with CPM |
| [`package-standalone.yml`](@ref standalone-workflow) | generates the single header and pushes it to the `standalone` branch |
| [`sanitizers.yml`](@ref sanitizers-workflow) | runs the tests under ASan and UBSan, with gcc and with clang |
| [`coverage.yml`](@ref coverage-workflow) | runs the tests under coverage and writes the rates to the job summary |
| [`precommit.yml`](@ref precommit-workflow) | runs the pre-commit hooks on every file, without a container |
| [`compile-cost.yml`](@ref compile-cost-workflow) | measures the compile cost of each unit, and compares it to `main` for a pull request |

## Example

A project calls three of them on each pull request with this workflow:

```yaml
on:
  pull_request: { branches: [main] }

jobs:
  precommit:
    name: Meta Checks
    uses: jfalcou/copacabana/.github/workflows/precommit.yml@b008ece7487f0fad697b08ed5d586df9cc22b587 # v10.1.0

  sanitizers:
    name: Sanitizers
    uses: jfalcou/copacabana/.github/workflows/sanitizers.yml@b008ece7487f0fad697b08ed5d586df9cc22b587 # v10.1.0
    with:
      image: ghcr.io/jfalcou/compilers:minimal-v1

  coverage:
    name: Coverage
    uses: jfalcou/copacabana/.github/workflows/coverage.yml@b008ece7487f0fad697b08ed5d586df9cc22b587 # v10.1.0
    with:
      project: mylib
      image: ghcr.io/jfalcou/compilers:doc-v1
```

## Parameters

`project` is the project name in lowercase, as in the target `mylib-doxygen` and the path `build/mylib.hpp`. CMake
options take it in uppercase, as in `MYLIB_BUILD_TEST`.

`image` is the full reference of the container image the jobs run in. `precommit.yml` and `sonar.yml` run without
a container, and the matrix files of `matrix.yml` and `architectures.yml` name their images. Every other workflow
requires `image`.

`timeout` is the time limit of a job in minutes, `120` by default and `30` in `sonar.yml`. The matrix files of
`matrix.yml` and `architectures.yml` set it.

## Images

[jfalcou/compilers](https://github.com/jfalcou/compilers) builds these images:

| Image | Tools | Jobs |
|---|---|---|
| `ghcr.io/jfalcou/compilers:minimal-v1` | GCC 15 and 16, Clang 22, CMake, Ninja, make, valgrind, git, Python 3, curl | rows of native compilers, sanitizers, standalone header, integration, compile cost |
| `ghcr.io/jfalcou/compilers:doc-v1` | the minimal image, with Doxygen and gcovr 7 | documentation, coverage |
| `ghcr.io/jfalcou/compilers:cross-v1` | the minimal image, with the cross toolchains, QEMU, and the Android NDK | rows of other architectures |
| `ghcr.io/jfalcou/compilers:wasm-v1` | the minimal image, with Emscripten | rows of WebAssembly |
| `ghcr.io/jfalcou/compilers:sycl-v1` | Intel oneAPI DPC++, after `/opt/intel/oneapi/setvars.sh` is sourced | rows of `icpx` and SYCL |
| `ghcr.io/jfalcou/compilers:v11` | the cross and WebAssembly images, with Doxygen, gcovr, GDB, and perf | a job that needs tools from several images |

Any image with the tools below works, and so does the runner for a matrix row when neither the row nor its file names
an image:

- a C++ compiler and CMake, for every workflow
- Ninja and git, for the documentation, standalone, and integration workflows
- Python 3, for the standalone header
- Doxygen, for the documentation
- gcovr and Python 3, for the coverage
- valgrind, for the matrix rows under memcheck
- Python 3 and curl, for the jobs of `architectures.yml`

## Permissions

Five workflows need the calling job to grant more than `contents: read`:

| Workflow | Permissions the calling job grants |
|---|---|
| `documentation.yml` | `contents: write`, to deploy to `gh-pages` |
| `package-standalone.yml` | `contents: write`, to push to `standalone`, and `pull-requests: write`, which the job of the workflow declares |
| `compile-cost.yml` | `actions: read`, to download the reference artifact of a run on `main`, and `contents: write`, for the job that publishes the `series` measurements |
| `architectures.yml` | `pull-requests: write`, to post the results as a comment |
| `sonar.yml` | `id-token: write`, for the SonarQube Cloud token |

A `permissions:` key on a job replaces the top-level `permissions:` of the file, so a job that calls `compile-cost.yml`
lists both:

```yaml
jobs:
  compile-cost:
    name: Compile Cost
    permissions:
      actions: read
      contents: write
    uses: jfalcou/copacabana/.github/workflows/compile-cost.yml@b008ece7487f0fad697b08ed5d586df9cc22b587 # v10.1.0
    with:
      project: mylib
      image: ghcr.io/jfalcou/compilers:minimal-v1
```

## Pins

The SonarQube Cloud rule `githubactions:S7637` fails the quality gate on an action pinned by a tag whose owner is
outside the trusted organizations.

Each `uses:` pins the full SHA of a **COPACABANA** commit, with the release tag in a comment:

```yaml
uses: jfalcou/copacabana/.github/workflows/coverage.yml@b008ece7487f0fad697b08ed5d586df9cc22b587 # v10.1.0
```

The **COPACABANA** `GIT_TAG` in `cmake/dependencies.cmake` names the same commit, so the workflows and the CMake
functions come from one version:

@snippet mylib/cmake/dependencies.cmake cpm

`tools/new-project.py` pins both to the head of the `main` branch of **COPACABANA**, or to the commit given with
`--copacabana-ref`.

To stay on a release, pin the commit of its tag, which `git ls-remote` prints:

```sh
git ls-remote https://github.com/jfalcou/copacabana refs/tags/v10.1.0
```

In a new project, `.github/dependabot.yml` has Dependabot update the action pins and the pre-commit hooks once a week,
with one grouped pull request per ecosystem. Dependabot updates both the SHA of a pin and its tag comment.

The `ignore` entry excludes the `jfalcou/*` references:

```yaml
version: 2
updates:
  - package-ecosystem: "github-actions"
    directory: "/"
    schedule:
      interval: "weekly"
    ignore:
      - dependency-name: "jfalcou/*"
```

## Matrices

[`matrix.yml`](@ref matrix-workflow) and [`architectures.yml`](@ref architectures-workflow) read platform matrices from
project files under `.github/matrices/`.

Each file names the presets of its rows and their images, and `CMakePresets.json` declares the
[presets](@ref presets) themselves.

## Stacks

Seven workflows run their checks only on the top pull request of a stack: `matrix.yml`, `architectures.yml`,
`sanitizers.yml`, `precommit.yml`, `coverage.yml`, `compile-cost.yml`, and `documentation.yml`. The top pull request
contains every change of the stack.

The other workflows run on every pull request of a stack.

On a pull request below the top of a stack, the jobs that a ruleset can require skip their steps, and each check passes
under the name a ruleset requires.

The coverage report, the compile-cost report, and the Doxygen warning check are skipped there.

## Notes

- The label `ci:full` on a pull request of a stack runs every check on that pull request. GitHub reads the label
  in the event that starts the run, so it applies from the next push, or immediately if the caller's trigger lists the
  `labeled` type.
