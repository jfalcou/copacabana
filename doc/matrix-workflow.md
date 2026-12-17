# Matrix workflow {#matrix-workflow}

`matrix.yml` starts a job for each row and configuration of a project's platform matrix, which it reads from a matrix
file in the calling repository. Each row names a CMake preset.

```yaml
jobs:
  linux:
    name: Linux
    uses: jfalcou/copacabana/.github/workflows/matrix.yml@b008ece7487f0fad697b08ed5d586df9cc22b587 # v10.1.0
    with:
      file: .github/matrices/linux.yml
```

[`architectures.yml`](@ref architectures-workflow) reads the same files and builds every row of an architecture in a
single job. `matrix.yml` ignores the keys that only `architectures.yml` reads: `slots` and `valgrind-job` in a file,
and `job` and `runs-on` in a row.

## Parameters

| Name | Default | Effect |
|---|---|---|
| `file` | required | matrix file in YAML or JSON, relative to the root of the calling repository |

## Matrix file

The matrix file names its rows and the values they share.

| Key | Default | Effect |
|---|---|---|
| `rows` | required | rows of the matrix |
| `configs` | `[Debug, Release]` | build configurations, each with one job per row |
| `runs-on` | `ubuntu-latest` | runner label, or list of labels |
| `image` | none | image tag for rows that name none. Without one, the job runs on the runner, without a container |
| `registry` | `ghcr.io/jfalcou/compilers` | image name, followed by the tag as `<registry>:<tag>` |
| `container-options` | none | container options passed to Docker |
| `build-targets` | none | space-separated targets of `cmake --build`, or the targets of the build preset if empty |
| `test-targets` | none | regular expression for `ctest -R`, or every test if empty |
| `memcheck` | `false` | whether the tests run a second time under valgrind |
| `directory` | `.` | directory of `CMakePresets.json`, relative to the repository root, where every step runs |
| `test-timeout` | `600` | seconds a test may take, four times as many under valgrind |
| `parallel` | `2` | number of build and test processes, a positive integer |
| `timeout` | `120` | minutes a job may take |

## Rows

Each row is a mapping that names its preset. A missing key inherits its value from the file, or else the default in the
table. A row without `memcheck` takes `true` instead of the value of the file.

| Key | Default | Effect |
|---|---|---|
| `preset` | required | configure, build, and test preset |
| `name` | `preset` | job name, before the configuration |
| `image` | `image` of the file | image tag of the row |
| `setup` | none | script sourced before the configure step, such as `/opt/intel/oneapi/setvars.sh` |
| `wrapper` | none | command that runs the configure step, such as `emcmake` |
| `args` | none | configure arguments after the preset |
| `test` | `true` | whether the row runs its tests: `false` only builds it |
| `memcheck` | `true` | whether the tests of the row run under valgrind, which also requires `memcheck: true` in the file |
| `build-targets` | `build-targets` of the file | build targets |
| `test-targets` | `test-targets` of the file | `ctest -R` expression for the tests |
| `parallel` | `parallel` of the file | number of build and test processes |

## Example

The following file runs four rows on Linux, all under valgrind except `icpx` and `wasm`:

```yaml
runs-on: ubuntu-latest
memcheck: true
rows:
  - { name: "gcc"   , preset: "gcc"   , image: "minimal-v1" }
  - { name: "clang" , preset: "clang" , image: "minimal-v1" }
  - { name: "icpx"  , preset: "icpx"  , image: "sycl-v1"   , setup: "/opt/intel/oneapi/setvars.sh", memcheck: false }
  - { name: "wasm"  , preset: "wasm"  , image: "wasm-v1"   , wrapper: "emcmake", memcheck: false }
```

## Description

In a row, `build-targets` or `test-targets` replaces the value of the file, even when empty.

`parallel` sets the number of processes of `cmake --build`, `ctest`, and valgrind. An empty value fails the build.

When the units of a platform take longer than one job allows, split them over several rows of the same file, each with
its `build-targets`, `test-targets`, and `parallel`:

```yaml
image: minimal-v1
build-targets: mylib-test
rows:
  - { name: "gcc core"  , preset: "gcc", build-targets: "mylib-core-test", test-targets: "core" }
  - { name: "gcc simd"  , preset: "gcc", build-targets: "mylib-simd-test", test-targets: "simd", parallel: 1 }
  - { name: "gcc whole" , preset: "gcc", build-targets: "" }
```

## Steps

Each job checks out the repository, then runs the following steps in `directory`:

- `setup`, if present, is sourced in the shell of the configure and build commands, and a missing script fails the
  step. The test and valgrind steps run without it.
- `wrapper`, if present, prefixes the configure command, as in `emcmake cmake --preset wasm`.
- `args` is appended after `--preset` and split on spaces, quotes included, so a value cannot contain a space. Each
  `$GITHUB_WORKSPACE` is replaced by the checkout root, written with forward slashes.
- The build gets `--target` when `build-targets` is not empty, and `ctest` gets `-R` when `test-targets` is not empty.

With the default values, the `gcc` row in `Debug` executes these commands:

```sh
cmake --preset gcc
cmake --build --preset gcc --config Debug --parallel 2
ctest --preset gcc --build-config Debug -j 2 --output-on-failure --no-tests=error --timeout 600
```

## Tests

A test fails after `test-timeout` seconds. A `test-targets` expression that matches no test fails the job, since
`ctest` runs with `--no-tests=error`.

A row sets `test: false` when its executables are built for another machine.

If the file sets `memcheck: true`, the tests run a second time under valgrind, with `ctest -T MemCheck` and a limit of
four times `test-timeout`. Tests then fail on memory errors and on definite or possible leaks. Rows with
`memcheck: false` or `test: false` are left out of valgrind.

With `memcheck: true` and the other default values, the valgrind command for the `gcc` row in `Debug` is:

```sh
ctest --test-dir build/gcc --preset gcc --build-config Debug -T MemCheck -j 2 --output-on-failure --no-tests=error \
      --timeout 2400 --overwrite MemoryCheckCommandOptions="--leak-check=full --errors-for-leak-kinds=definite,possible --error-exitcode=1 --num-callers=50"
```

## Preconditions

- Every [preset](@ref presets) the rows name exists as a configure, build, and test preset. Rows with `test: false` do
  not use the test preset.
- If `configs` lists several configurations, the presets must select a multi-config generator, such as
  `Ninja Multi-Config`.
- With `memcheck: true`, the binary directory of each preset is `build/<preset>`, where valgrind runs the tests.
- With `memcheck: true`, valgrind must be installed in the images of the rows it covers.
- Self-hosted runners work only in repositories owned by the same user or organization as **COPACABANA**, since
  GitHub gives a called workflow access to
  [the self-hosted runners of its caller](https://docs.github.com/en/actions/reference/workflows-and-actions/reusing-workflow-configurations)
  only when both have the same owner.

## Results

- A job for each row and configuration, named `<name> (<config>)`. A ruleset can require each as
  `<calling job> / <job>`, such as `Linux / gcc (Debug)`.
- A job `Read <file>`, which runs first and turns the file into the matrix. It fails if the file has no rows or if any
  row names no preset.
- On a pull request below the top of a stack, the matrix jobs run on `ubuntu-latest` without a container and skip
  their steps, unless the pull request has the `ci:full` label. `Read <file>` still reads the file, and each check
  passes under the name a ruleset requires.

## Notes

- A reusable workflow takes no list input, so `Read <file>` checks out the matrix file from the calling repository
  and passes its rows to the matrix job as outputs. The rows stay in YAML, with their comments.
- The workflow writes its steps inline instead of calling the [composite actions](@ref composite-actions). A relative
  `uses:` resolves in the tree of the caller, and a `uses:` naming `jfalcou/copacabana` would pin one
  **COPACABANA** version for every caller.
- Renaming a row renames its context, and a ruleset that still requires the old context
  [blocks the merge](@ref troubleshooting-ruleset).
- A row that differs from its preset by a single flag can pass that flag in `args`, such as
  `-DCMAKE_CXX_FLAGS=-stdlib=libc++`.
- The runner and the default image are set per file, so each platform has its file. A file can also have a single row,
  for the job that builds the documentation examples, or set `configs: [Release]`, for benchmarks.
