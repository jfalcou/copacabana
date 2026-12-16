# Composite actions {#composite-actions}

**COPACABANA** has four composite actions, in `.github/actions/`:

| Action | Effect |
|---|---|
| `config` | configures and builds a CMake preset |
| `test` | runs a preset's tests with `ctest`, and optionally under valgrind |
| [`image`](@ref image-action) | builds a project's Docker image and publishes it on GHCR |
| [`ci-cycle`](@ref ci-cycle-action) | reports the wall time of a commit's CI cycle on its pull request |

Use `config` and `test` in a job that [`matrix.yml`](@ref matrix-workflow) cannot run, such as a job with extra steps
around the build, or a job on self-hosted runners in a repository that the **COPACABANA** account does not own:

```yaml
steps:
  - uses: actions/checkout@v7
  - uses: jfalcou/copacabana/.github/actions/config@39bc073d522268fd195ba150b67787276d3554d2 # v10.0.0
    with:
      preset: gcc
      config: Debug
      targets: mylib-test
  - uses: jfalcou/copacabana/.github/actions/test@39bc073d522268fd195ba150b67787276d3554d2 # v10.0.0
    with:
      preset: gcc
      config: Debug
```

## Parameters

`config` takes the following inputs:

| Name | Default | Effect |
|---|---|---|
| `preset` | required | configure and build preset |
| `config` | required | build configuration, such as `Debug` |
| `targets` | none | space-separated build targets, or the build preset's targets if empty |
| `cmake-args` | none | configure arguments placed after the preset, overriding its values |
| `wrapper` | none | command that runs the configure step, such as `emcmake` |
| `setup-script` | none | script sourced before the configure step, such as `/opt/intel/oneapi/setvars.sh` |

`test` takes the following inputs:

| Name | Default | Effect |
|---|---|---|
| `preset` | required | test preset. With `memcheck`, valgrind runs the tests in `build/<preset>` |
| `config` | required | build configuration of the tests |
| `targets` | none | regular expression for `ctest -R`, or every test if empty |
| `memcheck` | `false` | `true` runs the tests a second time under valgrind, and any other value runs them once |

## Example

The following job builds and tests two presets in two configurations, each preset in its row's image:

```yaml
jobs:
  linux:
    runs-on: ubuntu-latest
    container:
      image: ghcr.io/jfalcou/compilers:${{ matrix.compiler.image }}
    strategy:
      fail-fast: false
      matrix:
        config: [Debug, Release]
        compiler:
          - { preset: "gcc"        , image: "minimal-v1" }
          - { preset: "gcc-aarch64", image: "cross-v1"   }
    steps:
      - uses: actions/checkout@v7
      - uses: jfalcou/copacabana/.github/actions/config@39bc073d522268fd195ba150b67787276d3554d2 # v10.0.0
        with:
          preset: ${{ matrix.compiler.preset }}
          config: ${{ matrix.config }}
          targets: mylib-test
      - uses: jfalcou/copacabana/.github/actions/test@39bc073d522268fd195ba150b67787276d3554d2 # v10.0.0
        with:
          preset: ${{ matrix.compiler.preset }}
          config: ${{ matrix.config }}
```

## Description

`config` runs its configure and build commands in a single step:

- `setup-script`, if given, is sourced in the shell of that step, and a missing script fails the step.
- `wrapper`, if given, prefixes the configure command, as in `emcmake cmake --preset wasm`.
- `cmake-args` is appended after `--preset` and split on spaces, quotes included, so no value can contain a space.
  `$GITHUB_WORKSPACE` is not expanded in it, while `${{ github.workspace }}` expands to the checkout root.
- `--target` is added to the build command if `targets` is not empty.

`test` runs `ctest` with its preset, and adds `-R` if `targets` is not empty. With `memcheck: true`, a second step
runs the same tests under valgrind with `ctest -T MemCheck`, in the binary directory `build/<preset>`.

For the `gcc` preset in `Debug` with `memcheck: true`, the commands are:

```sh
cmake --preset gcc
cmake --build --preset gcc --config Debug --parallel 2
ctest --preset gcc --build-config Debug -j 2 --output-on-failure
ctest --test-dir build/gcc --preset gcc --build-config Debug -T MemCheck -j 2 --output-on-failure
```

## Preconditions

- The preset passed to `config` exists as a configure and a build preset, and the preset passed to `test` exists as a
  test preset.
- The presets use a multi-config generator, such as `Ninja Multi-Config`: under another generator, the `config` input
  selects nothing.
- The job provides the compiler, CMake, and the preset's generator, from its container or its runner.
- With `memcheck: true`, valgrind is installed, the preset's binary directory is `build/<preset>`, and the project calls
  `include(CTest)`, which the
  [memory check](https://cmake.org/cmake/help/latest/manual/ctest.1.html#ctest-memcheck-step) of `ctest -T MemCheck`
  requires.

## Notes

- `targets` is a list of build targets for `config`, and a regular expression matching tests for `test`.
- Neither action declares a container: the job that calls them chooses its image, or none.
- The commands run in the checkout root, where `CMakePresets.json` must be. `--parallel 2` and `-j 2` are
  fixed, and `ctest` runs without `--timeout` and without `--no-tests=error`, so a `targets` expression that matches
  no test passes.
- The default valgrind options of `ctest` have no `--error-exitcode`, so a memory error that does not change the exit
  status of its test only shows in the memory checking results of the step log, and the step succeeds. `matrix.yml`
  fails on such an error.
- Neither action skips the pull requests below the top of a stack, so a job that calls them runs on every pull request
  of a stack.
- The [reusable workflows](@ref reusable-workflows) write these steps themselves instead of calling the actions,
  because a relative `uses:` line in a called workflow resolves against its caller's tree. A project's job calls the
  actions with their full reference, as above.
