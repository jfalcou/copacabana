@mainpage Common CMake Package Tools

**COPACABANA** contains the CMake functions and GitHub workflows that each C++ library repository would otherwise
copy:

- install rules and the package configuration that `find_package` reads
- test targets, sanitizers, and coverage
- a Doxygen site
- a single-header form of the library, and `.deb`, `.rpm`, and `.tar.gz` packages
- reusable workflows and composite actions for CI

The [CMake functions](@ref cmake-functions), named `copa_*`, need CMake 3.24 and work with any CI system.
The matrix, sanitizer, coverage, and compile cost workflows build a project through its CMake presets.
`tools/new-project.py` [creates a new project](@ref starting-a-project) from the **COPACABANA** template.

## CMake functions

A project keeps a copy of [CPM.cmake](https://github.com/cpm-cmake/CPM.cmake) in `cmake/`, fetches **COPACABANA** with
it, and includes the file that declares every function:

@snippet mylib/cmake/dependencies.cmake cpm

The `include` stops an in-source build with an error.

CPM sets `COPACABANA_SOURCE_DIR` to the **COPACABANA** source directory. A project that uses `FetchContent` or a
vendored copy must set it before the `include`:

@snippet fetch-content/cmake/dependencies.cmake fetch-content

## Workflows

`uses:` accepts a **COPACABANA** tag, branch, or commit. A project pins the full commit SHA, with the tag in a comment,
since a tag or a branch can move.

A project's `GIT_TAG` and `uses:` lines point to the same commit and move together, so the functions and the workflows
come from one version. This job calls the
[documentation workflow](@ref documentation-workflow):

```yaml
jobs:
  documentation:
    uses: jfalcou/copacabana/.github/workflows/documentation.yml@39bc073d522268fd195ba150b67787276d3554d2 # v10.0.0
    with:
      project: mylib
      image: ghcr.io/jfalcou/compilers:doc-v1
```
