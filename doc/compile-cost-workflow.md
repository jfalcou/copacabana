# Compile cost workflow {#compile-cost-workflow}

`compile-cost.yml` measures the peak memory and CPU time of every translation unit in a project. A push to `main`
records the measurement as the reference, and each pull request is compared to it.

```yaml
on:
  push:         { branches: [main] }   # records the reference
  pull_request: { branches: [main] }   # compares to the reference

jobs:
  compile-cost:
    name: Compile Cost
    permissions:
      actions: read                    # downloads the reference from main
      contents: write                  # pushes the series to ct-measures
    uses: jfalcou/copacabana/.github/workflows/compile-cost.yml@39bc073d522268fd195ba150b67787276d3554d2 # v10.0.0
    with:
      project: mylib
      image: ghcr.io/jfalcou/compilers:minimal-v1
```

## Parameters

| Name | Default | Effect |
|---|---|---|
| `project` | required | project name in lowercase, used in the target `<project>-compile-cost-report` and in the artifact names |
| `image` | required | full reference of the container image for the measurement |
| `preset` | `clang-compile-cost` | configure and build preset that turns the measurement on |
| `exclude` | none | regular expression on unit target names, whose matches are neither built nor measured |
| `jobs` | `2` | number of parallel compilations |
| `series` | `false` | whether the measurement of each push is recorded on the `ct-measures` branch |
| `timeout` | `120` | minutes a job may take |

## Example

The following call leaves out the units whose target names start with `doc.` and records the series:

```yaml
jobs:
  compile-cost:
    name: Compile Cost
    permissions:
      actions: read
      contents: write
    uses: jfalcou/copacabana/.github/workflows/compile-cost.yml@39bc073d522268fd195ba150b67787276d3554d2 # v10.0.0
    with:
      project: mylib
      image: ghcr.io/jfalcou/compilers:minimal-v1
      series: true
      exclude: '^doc\.'
```

## Description

The `Compile Cost` job configures the preset, then builds `<project>-compile-cost-report`, which rebuilds every measured
unit from a clean tree with `jobs` concurrent compilations.

These two commands reproduce the measurement of the example locally:

```sh
cmake --preset clang-compile-cost -DCOPA_COMPILE_COST_EXCLUDE='^doc\.'
CMAKE_BUILD_PARALLEL_LEVEL=2 cmake --build --preset clang-compile-cost --target mylib-compile-cost-report
```

### Reference

For a pull request, the reference is the `<project>-compile-cost-reference` artifact that the latest successful run of
the calling workflow file left on `main`.

Its CSV is passed at configure time as `COPA_COMPILE_COST_BASELINE`.

Without that artifact, the pull request is measured without deltas. The artifact is missing before the first merge,
after it expires, and when that run was not a push. The summary then starts with
`No reference from main was found, so this run has no delta.`

Call `compile-cost.yml` from a dedicated workflow file. A failed job elsewhere in the same file fails the run, and the
pull requests that follow take their reference from an older run.

### Exclusions

If `exclude` is set, its expression is passed at configure time as `COPA_COMPILE_COST_EXCLUDE` and printed at the top
of the summary. The `EXCLUDE` and `BASELINE` arguments of `copa_setup_compile_cost` override these variables.

The expression must leave at least one unit, or the configure step fails.

### Summary

The job summary starts with these totals:

- number of translation units, and their total CPU time
- heaviest unit, by peak memory
- median and ninth decile of the peaks
- module with the most CPU time, and its share of the build
- number of links, their CPU time, and the heaviest link
- with a reference, number of units whose peak grew by more than 5% and 16 MiB

Tables follow:

- three heaviest links
- with a reference, the units that grew the most, ten at most
- for each module, its three heaviest units, with modules sorted by decreasing CPU time

### Series

If `series` is `true`, each push also runs the `Compile Cost Series` job, which adds the CSV of its commit, `<sha>.csv`,
to the `ct-measures` branch and its totals to `index.json`. The first such run creates the branch.

A second run for the same commit replaces its entry in `index.json`.

## Preconditions

- The preset must exist as both a configure and a build preset, with the binary directory `build/<preset>`.
- Its compiler must be Clang, since only Clang implements `-fproc-stat-report`.
- It must configure the build exactly as the other CI jobs do, with the same toolchain, instruction set, and defines,
  since a missing define changes the code measured.
- It must enable the option that guards the project's call to
  [`copa_setup_compile_cost`](@ref copa_setup_compile_cost), which creates `<project>-compile-cost-report`, as the
  `clang-compile-cost` preset of the [presets](@ref presets) page does. With `exclude`, the call to
  `copa_setup_compile_cost` comes after the units are declared.
- The image provides Clang, CMake, Python 3, the generator of the preset, and curl when `series` is set.
- The calling job must grant `actions: read`, to download artifacts across runs, and `contents: write`, for
  `Compile Cost Series`. GitHub checks the permissions of every job before starting any, so `contents: write` is
  required even when `series` is `false`.

## Results

- The `Compile Cost` job, on an `ubuntu-latest` runner, and the `Compile Cost Series` job after a push with
  `series: true`.
- A ruleset can require the `Compile Cost` job as `<calling job> / <job>`, such as `Compile Cost / Compile Cost`.
- An artifact containing `<project>-compile-cost.csv`, the raw measurement with one line per compiler or linker process,
  and `<project>-compile-cost.md`, a table of every unit. It is named
  `<project>-compile-cost-reference` and kept 90 days after a push, and named `<project>-compile-cost` and kept 14 days
  after any other event.
- With `series: true`, a push also uploads the artifact `<project>-ct-measures`, kept one day, which
  `Compile Cost Series` publishes.
- The artifact is uploaded even if a previous step failed, provided its files exist.
- On a pull request below the top of a stack, `Compile Cost` is skipped unless the pull request has the `ci:full` label.
  A skipped job reports success to a ruleset.

## Notes

- Two runs of the same code give the same peak memory to the MiB, while their CPU time varies by a fifth, so a memory
  difference is significant and a time difference of that order is noise.
- The default of `jobs`, `2`, is how many compilations of units peaking above 3 GiB fit together on a hosted runner
  with 4 cores and 15 GiB. Measure the peaks before raising it.
- The job always runs on `ubuntu-latest`, a hosted runner, since builds that share its machine skew the peaks.
- The CSV of any artifact opens in `compile-cost.html`, a page that [`copa_setup_doxygen`](@ref copa_setup_doxygen)
  writes into the documentation site of the project. Its second slot, `Baseline`, takes a reference CSV and fills the
  delta column.
- `compile-cost.html` draws the `ct-measures` series if the project passes its GitHub repository to
  [`copa_project_version`](@ref copa_project_version) as `REPOSITORY`. The series job downloads `index.json` without
  authentication, so the `index.json` of a private repository keeps only its latest entry.
