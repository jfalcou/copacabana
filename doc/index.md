@mainpage Common CMake Package Tools

**COPACABANA** gathers the CMake functions and the GitHub workflows that each repository of a C++ library would
otherwise hold:

- install rules and the package configuration that `find_package` reads
- test targets, sanitizers, and coverage
- a Doxygen site
- a single-header form of the library, and `.deb`, `.rpm`, and `.tar.gz` packages
- reusable workflows and composite actions for the continuous integration

The [CMake functions](@ref cmake-functions), named `copa_*`, need CMake 3.24 and work with any continuous integration.
The matrix, sanitizer, coverage, and compile cost workflows build a project through its CMake presets.

## CMake functions

A project fetches **COPACABANA** with [CPM.cmake](https://github.com/cpm-cmake/CPM.cmake), from a copy of `CPM.cmake` in
its `cmake/` directory, and includes one file of **COPACABANA**, which declares every function:

@snippet mylib/cmake/dependencies.cmake cpm

CPM sets `COPACABANA_SOURCE_DIR`, the directory of **COPACABANA**. If the project uses `FetchContent` or a copy of its
own, it must set this variable before the `include`:

@snippet fetch-content/cmake/dependencies.cmake fetch-content

An in-source build is an error.

## Workflows

A job calls a reusable workflow by `uses:`, on a tag, a branch, or a commit of **COPACABANA**. A full commit, labeled
by its tag, stays fixed where a tag or a branch can move. This job calls the
[documentation workflow](@ref documentation-workflow):

```yaml
jobs:
  documentation:
    uses: jfalcou/copacabana/.github/workflows/documentation.yml@39bc073d522268fd195ba150b67787276d3554d2 # v10.0.0
    with:
      project: mylib
      image: ghcr.io/jfalcou/compilers:doc-v1
```

The `GIT_TAG` of the CMake side and every `uses:` of a project point to one commit, so that the functions and the
workflows come from the same version, and are moved to the next one together.
