# Integration workflow {#integration-workflow}

`integration.yml` builds and tests three consumers of a project.

The consumers use the installed project, the project fetched with `FetchContent`, and the project fetched with CPM.

```yaml
jobs:
  integration:
    name: Integration
    uses: jfalcou/copacabana/.github/workflows/integration.yml@b008ece7487f0fad697b08ed5d586df9cc22b587 # v10.1.0
    with:
      project: mylib
      image: ghcr.io/jfalcou/compilers:minimal-v1
      cxx-compiler: g++-16             # optional, chosen by CMake otherwise
```

## Parameters

| Name | Default | Effect |
|---|---|---|
| `project` | required | lowercase project name, used in the option `<PROJECT>_BUILD_TEST=OFF` |
| `image` | required | full reference of the jobs' container image |
| `cxx-compiler` | chosen by CMake | `CMAKE_CXX_COMPILER` of the project that the `install` job builds and of the `fetch-content` and `cpm` consumers. The `install` consumer keeps the compiler that CMake chooses |
| `cxx-flags` | none | `CMAKE_CXX_FLAGS` for every configure |
| `timeout` | `120` | minutes a job may take |

## Description

Each job configures its consumer with Ninja, builds it, and runs its tests with `ctest --verbose --no-tests=error`.
The jobs differ in how they configure:

- `install` configures the project with `-D<PROJECT>_BUILD_TEST=OFF` and builds its `install` target, which installs
  it in the container's default prefix. It then configures `test/integration/install-test/` against that installation.
- `fetch-content` configures `test/integration/fetch-test/` with `-D<PROJECT>_BUILD_TEST=OFF` and `-DGIT_BRANCH`.
- `cpm` configures `test/integration/cpm-test/` with `-D<PROJECT>_BUILD_TEST=OFF` and `-DGIT_BRANCH`.

`GIT_BRANCH` is the head branch of a pull request, or the pushed branch.

`install` builds the run's checkout, which is the merge commit for a pull request.

`fetch-content` and `cpm` fetch the tip of `GIT_BRANCH`, without `main` merged in.

## Preconditions

- The project contains three consumers. Each builds a program against the project and registers at least one
  test:
  - `test/integration/install-test/`: `find_package` of the installed project
  - `test/integration/fetch-test/`: `FetchContent` of the project at the branch `GIT_BRANCH`
  - `test/integration/cpm-test/`: `CPMAddPackage` of the project at the branch `GIT_BRANCH`
- The project has install rules and a package configuration, such as those
  [`copa_setup_install`](@ref copa_setup_install) writes.
- The image provides a C++ compiler, CMake, Ninja, and git.

`tools/new-project.py` writes the three consumers. `fetch-test` and `cpm-test` fetch the URL passed to the script with
`--remote`.

## Results

- Three jobs on `ubuntu-latest`: `install`, `fetch-content`, and `cpm`. They run at every call, below the top of a
  stack too. A ruleset can require each as `<calling job> / <job>`, such as `Integration / cpm`.
- The job of a consumer that registers no test fails, since `ctest` runs with `--no-tests=error`.

## Notes

- A consumer that ignores `GIT_BRANCH` tests another commit, and its job still passes.
- The consumers that `tools/new-project.py` writes fetch the branch from the project's remote. On a pull request from a
  fork, `fetch-content` and `cpm` fail when the fork's branch is missing from that remote, and test the remote's branch
  instead when a branch of the same name exists there.
- In a new project, the job `integration` calls this workflow and sets no `name:`. The call runs only on a push to
  `main`, so the contexts of the workflow, such as `integration / cpm`, never appear on a pull request.
- When a consumer calls `FetchContent_MakeAvailable(<dep>)` for a dependency whose test option defaults to `ON`, the
  tests of the dependency are registered in the CTest of the consumer and run in its job. `FetchContent` has no
  `OPTIONS` argument, unlike `CPMAddPackage`, so set the option in the cache before the call. `<DEP>` and `<dep>` are
  the name of the dependency in uppercase and in lowercase:

  ```cmake
  set(<DEP>_BUILD_TEST OFF CACHE BOOL "" FORCE)
  FetchContent_MakeAvailable(<dep>)
  ```
