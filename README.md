<img src="https://raw.githubusercontent.com/jfalcou/copacabana/refs/heads/main/doc/logo.svg" alt="COPACABANA logo: two pairs of orange braces standing in brown waves" width="8%" align="left"/>

# COPACABANA - Common CMake Package Tools

[![Release](https://img.shields.io/github/v/release/jfalcou/copacabana?style=plastic&label=release)](https://github.com/jfalcou/copacabana/releases/latest)
[![License](https://img.shields.io/badge/license-BSL-green?style=plastic)](./LICENSE)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.25161053-blue?style=plastic)](https://doi.org/10.5281/zenodo.25161053)
[![Discord](https://img.shields.io/discord/692734675726237696?style=plastic)](https://discord.gg/8A4Q4HkhcW)
[![CI](https://github.com/jfalcou/copacabana/actions/workflows/unit.yml/badge.svg?branch=main)](https://github.com/jfalcou/copacabana/actions/workflows/unit.yml?query=branch%3Amain)

<br clear="left"/>

## Purpose

**COPACABANA** is a set of CMake functions and GitHub workflows for C++ libraries, covering:

- install rules and the package configuration that `find_package` reads
- test targets, sanitizers, coverage, and compile cost reports
- a Doxygen site
- a single-header form of the library, and `.deb`, `.rpm`, and `.tar.gz` packages
- reusable workflows and composite actions for CI

The functions and the workflows can be used separately. The functions, named `copa_*`, need CMake 3.24 and work with
any CI system. The matrix, sanitizer, coverage, and compile cost workflows build a project through its
CMake presets.

## New Project

`tools/new-project.py` generates a new library with its sources, tests, documentation, presets, and workflows.
`--remote` is the URL of the repository it will be pushed to:

```bash
git clone https://github.com/jfalcou/copacabana.git
copacabana/tools/new-project.py mylib --remote https://github.com/example/mylib --brief "A C++20 library"
```

The new project is pinned to the current head of **COPACABANA**'s `main`, unless `--copacabana-ref` gives another
commit. The other options are described in [Starting a project](https://jfalcou.github.io/copacabana/starting-a-project.html).

## Existing Project

A header-only library `mylib` has its headers in `include/mylib/` and one source per test in `test/unit/`.

The project fetches **COPACABANA** with [CPM.cmake](https://github.com/cpm-cmake/CPM.cmake), which it keeps in `cmake/`:

```bash
wget -P cmake https://github.com/cpm-cmake/CPM.cmake/releases/latest/download/CPM.cmake
```

`cmake/dependencies.cmake` pins the version and includes the file that declares every function:

```cmake
include(cmake/CPM.cmake)

CPMAddPackage(NAME COPACABANA GITHUB_REPOSITORY jfalcou/copacabana GIT_TAG v10.0.0)
include(${COPACABANA_SOURCE_DIR}/copacabana/cmake/copacabana.cmake)
```

The root `CMakeLists.txt` declares the options, the library, and the tests:

- `MYLIB_BUILD_TEST` defaults to `PROJECT_IS_TOP_LEVEL`, so the tests are not built when another project includes
  `mylib`.
- `copa_setup_install` creates the target `mylib::mylib` and its install rules, and requires the headers in `include/`.
- `mylib_tests` has the options shared by the tests.

```cmake
cmake_minimum_required(VERSION 3.24)
project(mylib LANGUAGES CXX)

include(cmake/dependencies.cmake)

copa_project_version(MAJOR 1 MINOR 0 REPOSITORY https://github.com/example/mylib)

copa_add_option(MYLIB_BUILD_TEST "Build the tests of MYLIB" ${PROJECT_IS_TOP_LEVEL})
copa_add_option(MYLIB_ENABLE_SANITIZERS "Run the tests with ASan and UBSan" OFF)
copa_add_option(MYLIB_ENABLE_COVERAGE "Measure the coverage of the tests" OFF)
copa_show_options()

copa_setup_install(LIBRARY mylib FEATURES cxx_std_20 INCLUDE ${PROJECT_SOURCE_DIR}/include/mylib)

if(MYLIB_BUILD_TEST)
  add_library(mylib_tests INTERFACE)
  target_link_libraries(mylib_tests INTERFACE mylib::mylib)

  if(MYLIB_ENABLE_SANITIZERS)
    copa_setup_sanitizers(mylib_tests ENABLE_ASAN ENABLE_UBSAN)
  endif()

  enable_testing()
  add_subdirectory(test)

  if(MYLIB_ENABLE_COVERAGE)
    copa_setup_coverage(mylib_tests)
  endif()
endif()
```

`test/CMakeLists.txt` declares one test per source, all built by the target `mylib-test`:

```cmake
copa_glob_unit(PATTERN "unit/*.cpp" INTERFACE mylib_tests)
```

These commands build and run the tests, then install the library with its package configuration:

```bash
cmake -S . -B build
cmake --build build --target mylib-test
ctest --test-dir build
cmake --install build --prefix install
```

`-DMYLIB_ENABLE_SANITIZERS=ON` runs the tests under ASan and UBSan. With `-DMYLIB_ENABLE_COVERAGE=ON`, the target
`mylib-coverage-report` writes a coverage report.

Another project finds the installed library if its `CMAKE_PREFIX_PATH` contains the `install` directory:

```cmake
find_package(mylib REQUIRED)
target_link_libraries(your_target PRIVATE mylib::mylib)
```

## Continuous Integration

`matrix.yml` builds and tests a project with each compiler in a list, in `Debug` and `Release`. It uses the
configure, build, and test presets of `CMakePresets.json`:

```json
{
  "version": 4,
  "configurePresets": [
    { "name": "base", "hidden": true, "generator": "Ninja Multi-Config",
      "binaryDir": "${sourceDir}/build/${presetName}" },
    { "name": "gcc"  , "inherits": "base", "cacheVariables": { "CMAKE_CXX_COMPILER": "g++" } },
    { "name": "clang", "inherits": "base", "cacheVariables": { "CMAKE_CXX_COMPILER": "clang++" } }
  ],
  "buildPresets": [
    { "name": "gcc"  , "configurePreset": "gcc"  , "targets": "mylib-test" },
    { "name": "clang", "configurePreset": "clang", "targets": "mylib-test" }
  ],
  "testPresets": [
    { "name": "gcc"  , "configurePreset": "gcc"   },
    { "name": "clang", "configurePreset": "clang" }
  ]
}
```

`.github/matrices/linux.yml` has one row per compiler. `image` is a tag of the
[jfalcou/compilers](https://github.com/jfalcou/compilers) images:

```yaml
image: minimal-v1
rows:
  - { name: "g++"    , preset: "gcc"   }
  - { name: "clang++", preset: "clang" }
```

`.github/workflows/ci.yml` calls the workflow pinned to a **COPACABANA** commit, with its tag in a comment:

```yaml
name: CI
on:
  pull_request:
    branches: [main]

jobs:
  linux:
    name: Linux
    uses: jfalcou/copacabana/.github/workflows/matrix.yml@b008ece7487f0fad697b08ed5d586df9cc22b587 # v10.1.0
    with:
      file: .github/matrices/linux.yml
```

The other workflows need more files, such as the presets `gcc-sanitize` and `clang-sanitize` for `sanitizers.yml`, or
three small projects in `test/integration/` for `integration.yml`. A project generated by
`tools/new-project.py` has all of them by default.

## CMake Functions

| Subject | Functions |
| --- | --- |
| [Packaging and install](https://jfalcou.github.io/copacabana/packaging-and-install.html) | `copa_project_version`, `copa_add_option`, `copa_show_options`, `copa_setup_install`, `copa_setup_standalone`, `copa_setup_cpack` |
| [Test targets](https://jfalcou.github.io/copacabana/test-targets.html) | `copa_setup_test_targets`, `copa_glob_unit`, `copa_make_unit`, `copa_make_single_unit`, `copa_glob_failure_unit`, `copa_make_failure_unit` |
| [Sanitizers and coverage](https://jfalcou.github.io/copacabana/sanitizers-and-coverage.html) | `copa_setup_sanitizers`, `copa_setup_coverage` |
| [Compile cost](https://jfalcou.github.io/copacabana/compile-cost.html) | `copa_setup_compile_cost`, `copa_setup_time_trace`, `copa_setup_heavy_pool` |
| [Documentation and tooling](https://jfalcou.github.io/copacabana/documentation-and-tooling.html) | `copa_setup_doxygen`, `copa_setup_pch`, `copa_setup_precommit_hooks` |

## Workflows

| Workflow | Effect |
| --- | --- |
| [`documentation.yml`](https://jfalcou.github.io/copacabana/documentation-workflow.html) | builds the Doxygen site and deploys it to GitHub Pages |
| [`integration.yml`](https://jfalcou.github.io/copacabana/integration-workflow.html) | uses the library from an install, from `FetchContent`, and from CPM |
| [`matrix.yml`](https://jfalcou.github.io/copacabana/matrix-workflow.html) | builds and tests a platform matrix, in one job per row and configuration |
| [`architectures.yml`](https://jfalcou.github.io/copacabana/architectures-workflow.html) | builds and tests platform matrices in one job per architecture |
| [`sanitizers.yml`](https://jfalcou.github.io/copacabana/sanitizers-workflow.html) | runs the tests under ASan and UBSan, with GCC and Clang |
| [`coverage.yml`](https://jfalcou.github.io/copacabana/coverage-workflow.html) | measures the coverage of the tests |
| [`compile-cost.yml`](https://jfalcou.github.io/copacabana/compile-cost-workflow.html) | measures the compile cost of each unit, and its change from `main` |
| [`package-standalone.yml`](https://jfalcou.github.io/copacabana/standalone-workflow.html) | pushes the single header to the `standalone` branch |
| [`precommit.yml`](https://jfalcou.github.io/copacabana/precommit-workflow.html) | runs the pre-commit hooks on every file |
| [`sonar.yml`](https://jfalcou.github.io/copacabana/sonar-workflow.html) | analyzes the project on SonarQube Cloud |

Four composite actions cover the other jobs:

- [`config` and `test`](https://jfalcou.github.io/copacabana/composite-actions.html) build and test a CMake preset.
- [`ci-cycle`](https://jfalcou.github.io/copacabana/ci-cycle-action.html) reports the CI duration on a pull
  request.
- [`image`](https://jfalcou.github.io/copacabana/image-action.html) builds and publishes the Docker image of a project.

## Version

A project pins a version of **COPACABANA** in its `GIT_TAG` and in each `uses:`, and both point to the same commit.
Dependabot updates neither: a new project's Dependabot settings ignore `jfalcou/*` in `uses:` lines, and no Dependabot
ecosystem reads `CPMAddPackage`. This command prints the commit of a tag:

```bash
git ls-remote https://github.com/jfalcou/copacabana refs/tags/v10.0.0
```

Without CPM, a project that uses `FetchContent` or a vendored copy sets `COPACABANA_SOURCE_DIR` to the **COPACABANA**
source directory before the `include`. In-source builds are rejected.

## Documentation

- The [documentation site](https://jfalcou.github.io/copacabana/) describes the CMake functions, the workflows, the
  [presets](https://jfalcou.github.io/copacabana/presets.html) that they use, the composite actions, and the
  [targets and packages of a project](https://jfalcou.github.io/copacabana/project-anatomy.html). It follows `main`.
- Its [change log](https://jfalcou.github.io/copacabana/changelog.html) lists the changes of each release.

## License

**COPACABANA** is licensed under the [Boost Software License 1.0](LICENSE).
