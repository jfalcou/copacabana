@mainpage Common CMake Package Tools

**COPACABANA** gathers the CMake functions and the GitHub workflows that each repository of a C++ library would
otherwise hold:

- install rules and the package configuration that `find_package` reads
- test targets, sanitizers, and coverage
- a Doxygen site
- a single-header form of the library, and `.deb`, `.rpm`, and `.tar.gz` packages
- reusable workflows and composite actions for the continuous integration

The CMake functions, named `copa_*`, need CMake 3.24 and work with any continuous integration. The matrix, sanitizer,
coverage, and compile cost workflows build a project through its CMake presets.

## CMake functions

A project fetches **COPACABANA** with [CPM.cmake](https://github.com/cpm-cmake/CPM.cmake), from a copy of `CPM.cmake` in
its `cmake/` directory, and includes one file of **COPACABANA**, which declares every function:

```cmake
include(cmake/CPM.cmake)

CPMAddPackage(NAME COPACABANA GITHUB_REPOSITORY jfalcou/copacabana
              GIT_TAG 95054d7b00a79414ec717fdf0b770f7c9338b789) # v9.0.0

include(${COPACABANA_SOURCE_DIR}/copacabana/cmake/copacabana.cmake)
```

CPM sets `COPACABANA_SOURCE_DIR`, the directory of **COPACABANA**. If the project uses `FetchContent` or a copy of its
own, it must set this variable before the `include`:

```cmake
FetchContent_MakeAvailable(copacabana)
set(COPACABANA_SOURCE_DIR ${copacabana_SOURCE_DIR})
```

An in-source build is an error.

## Workflows

A job calls a reusable workflow by `uses:`, on a tag, a branch, or a commit of **COPACABANA**. A full commit, labeled
by its tag, stays fixed where a tag or a branch can move. This job calls the
[documentation workflow](@ref documentation-workflow):

```yaml
jobs:
  documentation:
    uses: jfalcou/copacabana/.github/workflows/documentation.yml@95054d7b00a79414ec717fdf0b770f7c9338b789 # v9.0.0
    with:
      project: mylib
      image: ghcr.io/jfalcou/compilers:doc-v1
```

The `GIT_TAG` of the CMake side and every `uses:` of a project point to one commit, so that the functions and the
workflows come from the same version, and are moved to the next one together.
