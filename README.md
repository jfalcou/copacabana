<img src="https://raw.githubusercontent.com/jfalcou/copacabana/refs/heads/main/doc/logo.svg" alt="COPACABANA logo: two pairs of orange braces standing in brown waves" width="8%" align="left"/>

# COPACABANA - Common CMake Package Tools

[![Release](https://img.shields.io/github/v/release/jfalcou/copacabana?style=plastic&label=release)](https://github.com/jfalcou/copacabana/releases/latest)
[![License](https://img.shields.io/badge/license-BSL-green?style=plastic)](./LICENSE)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.25161053-blue?style=plastic)](https://doi.org/10.5281/zenodo.25161053)
[![Discord](https://img.shields.io/discord/692734675726237696?style=plastic)](https://discord.gg/8A4Q4HkhcW)
[![CI](https://github.com/jfalcou/copacabana/actions/workflows/unit.yml/badge.svg?branch=main)](https://github.com/jfalcou/copacabana/actions/workflows/unit.yml?query=branch%3Amain)

<br clear="left"/>

## Purpose

**COPACABANA** is a set of CMake functions and GitHub workflows for C++ libraries. It provides:

- install rules and the package configuration that `find_package` reads
- test targets, sanitizers, coverage, and compile cost reports
- a Doxygen site
- a single-header form of the library, and `.deb`, `.rpm`, and `.tar.gz` packages
- reusable workflows and composite actions for the continuous integration

The functions and the workflows can be used separately. The functions, named `copa_*`, need CMake 3.24 and work with
any continuous integration. The matrix, sanitizer, coverage, and compile cost workflows build a project through its
CMake presets.

## New Project

`tools/new-project.py` writes the files of a new library: its sources, its tests, its documentation, its CMake presets,
and its workflows. `--remote` is the URL of the future repository:

```bash
git clone https://github.com/jfalcou/copacabana.git
copacabana/tools/new-project.py mylib --remote https://github.com/example/mylib --brief "A C++20 library"
```

The new project uses the last commit of `main` in **COPACABANA**, unless `--copacabana-ref` names another one. The other
options are described in [Starting A Project](https://github.com/jfalcou/copacabana/wiki/Starting-A-Project).

## Existing Project

A header-only library `mylib` has its headers in `include/mylib/` and one source per test in `test/unit/`.

[CPM.cmake](https://github.com/cpm-cmake/CPM.cmake) fetches **COPACABANA**. The project has a copy of it in `cmake/`:

```bash
wget -P cmake https://github.com/cpm-cmake/CPM.cmake/releases/latest/download/CPM.cmake
```

`cmake/dependencies.cmake` names the version, and includes the file that declares every function:

```cmake
include(cmake/CPM.cmake)

CPMAddPackage(NAME COPACABANA GITHUB_REPOSITORY jfalcou/copacabana GIT_TAG v10.0.0)
include(${COPACABANA_SOURCE_DIR}/copacabana/cmake/copacabana.cmake)
```

The root `CMakeLists.txt` declares the options, the library, and the tests:

- With `PROJECT_IS_TOP_LEVEL` as default, the tests are not built in a project that includes `mylib`.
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

`matrix.yml` builds and tests a project with each compiler of a list, in `Debug` and in `Release`. It uses the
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

`.github/matrices/linux.yml` has one row per compiler. `image` is the tag of an image of
[jfalcou/compilers](https://github.com/jfalcou/compilers):

```yaml
image: minimal-v1
rows:
  - { name: "g++"    , preset: "gcc"   }
  - { name: "clang++", preset: "clang" }
```

`.github/workflows/ci.yml` calls the workflow on a commit of **COPACABANA**, followed by its tag as a comment:

```yaml
name: CI
on:
  pull_request:
    branches: [main]

jobs:
  linux:
    name: Linux
    uses: jfalcou/copacabana/.github/workflows/matrix.yml@39bc073d522268fd195ba150b67787276d3554d2 # v10.0.0
    with:
      file: .github/matrices/linux.yml
```

The other workflows need more files, such as the presets `gcc-sanitize` and `clang-sanitize` for `sanitizers.yml`, or
three small projects in `test/integration/` for `integration.yml`. By default, a project written by
`tools/new-project.py` contains all of them.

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
| [`integration.yml`](https://github.com/jfalcou/copacabana/wiki/Integration-Workflow) | uses the library from an install, from `FetchContent`, and from CPM |
| [`matrix.yml`](https://github.com/jfalcou/copacabana/wiki/Matrix-Workflow) | builds and tests a platform matrix, in one job per row and configuration |
| [`architectures.yml`](https://github.com/jfalcou/copacabana/wiki/Architectures-Workflow) | builds and tests platform matrices in one job per architecture |
| [`sanitizers.yml`](https://github.com/jfalcou/copacabana/wiki/Sanitizers-Workflow) | runs the tests under ASan and UBSan, with GCC and Clang |
| [`coverage.yml`](https://github.com/jfalcou/copacabana/wiki/Coverage-Workflow) | measures the coverage of the tests |
| [`compile-cost.yml`](https://github.com/jfalcou/copacabana/wiki/Compile-Cost-Workflow) | measures the compile cost of each unit, and its change from `main` |
| [`package-standalone.yml`](https://github.com/jfalcou/copacabana/wiki/Standalone-Workflow) | pushes the single header to the `standalone` branch |
| [`precommit.yml`](https://github.com/jfalcou/copacabana/wiki/Precommit-Workflow) | runs the pre-commit hooks on every file |
| [`sonar.yml`](https://jfalcou.github.io/copacabana/sonar-workflow.html) | analyzes the project on SonarQube Cloud |

Four composite actions cover the other jobs:

- [`config` and `test`](https://github.com/jfalcou/copacabana/wiki/Composite-Actions) build and test a CMake preset.
- [`ci-cycle`](https://github.com/jfalcou/copacabana/wiki/CI-Cycle-Action) reports the duration of the continuous
  integration on a pull request.
- [`image`](https://github.com/jfalcou/copacabana/wiki/Image-Action) builds and publishes the Docker image of a project.

## Version

A project names a version of **COPACABANA** in its `GIT_TAG` and in each `uses:`. Both are moved together, so that the
functions and the workflows come from the same version. Dependabot can update the `uses:` lines, and never `GIT_TAG`,
which is updated by hand. This command prints the commit of a tag:

```bash
git ls-remote https://github.com/jfalcou/copacabana refs/tags/v10.0.0
```

If `FetchContent` or a copy of the sources replaces CPM, the project must set `COPACABANA_SOURCE_DIR` to the directory
of **COPACABANA** before the `include`. An in-source build is an error.

## Documentation

- The [documentation site](https://jfalcou.github.io/copacabana/) describes the CMake functions, the documentation
  workflow, and the Sonar workflow. It follows `main`, and its
  [change log](https://jfalcou.github.io/copacabana/changelog.html) lists the changes of each release.
- The [wiki](https://github.com/jfalcou/copacabana/wiki) describes the other workflows, the
  [presets](https://github.com/jfalcou/copacabana/wiki/Presets) that they use, and the
  [targets and packages of a project](https://github.com/jfalcou/copacabana/wiki/Project-Anatomy). It also compares
  [six libraries](https://github.com/jfalcou/copacabana/wiki/What-Adopting-It-Measured) before and after their move to
  **COPACABANA**.

## License

**COPACABANA** is licensed under the [Boost Software License 1.0](LICENSE).
