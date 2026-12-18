# Architectures workflow {#architectures-workflow}

`architectures.yml` runs platform matrices with a job for each architecture. Rows that share an architecture are built
and tested concurrently on their runner, and a comment on the pull request summarizes the results of every job.

```yaml
jobs:
  unit:
    name: Unit
    permissions:
      contents: read
      pull-requests: write             # posts the results comment
    uses: jfalcou/copacabana/.github/workflows/architectures.yml@b008ece7487f0fad697b08ed5d586df9cc22b587 # v10.1.0
    with:
      files: |
        .github/matrices/linux.yml
        .github/matrices/cross.yml
```

## Parameters

| Name | Default | Effect |
|---|---|---|
| `files` | required | matrix files, one per line, relative to the root of the calling repository |
| `runs-on` | `ubuntu-latest` | runner of `Plan` and `Report`, as a label or a JSON list of labels |

## Matrix file

Files and rows take the same keys as the [matrix files](@ref matrix-workflow) of `matrix.yml`, except `parallel`,
which is ignored. A file takes two more keys:

| Key | Default | Effect |
|---|---|---|
| `slots` | cores of the runner | maximum number of concurrent processes of a job, across its rows |
| `valgrind-job` | `true` | whether valgrind runs in a separate job. With `false`, it runs in the job of each row, after the tests |

A row takes two more keys:

| Key | Default | Effect |
|---|---|---|
| `job` | file name, without its extension | job that builds the row |
| `runs-on` | `runs-on` of the file | runner of the row |

## Example

The following `linux.yml` defines three jobs, named `linux`, `arm`, and `linux valgrind`:

```yaml
runs-on: ubuntu-latest
image: minimal-v1
slots: 4
memcheck: true
build-targets: mylib-test
rows:
  - { name: "gcc"    , preset: "gcc"   }
  - { name: "clang"  , preset: "clang" }
  - { name: "aarch64", preset: "gcc-aarch64", job: "arm", image: "cross-v1", memcheck: false }
```

## Rows per job

The duration of a run depends on how the rows are grouped into jobs:

- Rows that share a self-hosted runner are faster in a single job, since its rows are built concurrently: 751 s
  instead of 20 min for a group of GPU rows, and 17 min 20 s instead of about 35 min for 18 jobs.
- Short rows on GitHub-hosted runners are faster in a single job, since each image is set up only once: 150 s for the
  longest of 4 jobs that build 14 variants.
- Long rows are slower in a single job when each of them would otherwise have its own hosted runner: 37 min for 14
  variants in one job, compared to 10 min in separate hosted jobs.

## Description

Each row is configured with `cmake --preset <preset> -B build/jobs/<row>`, then built and tested in that directory for
every configuration. `<row>` is the name of the row, with spaces and special characters replaced by `-`.

- A variant is a row in one configuration.
- The build covers `build-targets`, or else the targets of the build preset that has the name of the row's `preset`,
  inherited presets included. If no such preset exists, or if it names no targets, the row builds the default
  target.
- `ctest --test-dir build/jobs/<row>` runs the tests, so test presets are ignored.
- A GNU make jobserver with `slots` tokens limits the concurrent processes of Ninja, make, and `ctest`.
- `setup` is sourced before every command of the row, test commands included.
- `args` is split as a shell splits it, so a quoted value can contain spaces.
- A row without `memcheck` takes the value of its file, `false` by default. Unlike in `matrix.yml`, a row with
  `memcheck: true` runs under valgrind even when the file does not set `memcheck`.

To run a job outside GitHub, call `tools/arch_job.py` from the project root, where `<copacabana>` is the path
of a **COPACABANA** clone:

```sh
<copacabana>/tools/arch_job.py run --file .github/matrices/linux.yml --job linux
```

## Preconditions

- The calling job grants both permissions shown above.
- Each row has a configure preset. If `configs` lists several configurations, these presets must select a multi-config
  generator, such as `Ninja Multi-Config`.
- The job images, or the runners when no image is given, must provide Python 3, curl, CMake 3.29 or later, Ninja 1.13 or
  GNU make 4.4 or later, and valgrind for the rows with `memcheck`.
- The runner of `Plan` and `Report` provides Python 3 and curl, with PyYAML or pip.
- Self-hosted runners work only in repositories owned by the same user or organization as **COPACABANA**, since
  GitHub gives a called workflow access to
  [the self-hosted runners of its caller](https://docs.github.com/en/actions/reference/workflows-and-actions/reusing-workflow-configurations)
  only when both have the same owner.

## Results

- Jobs named after the values of `job`, which run between `Plan` and `Report` and fail if any of their variants fails.
  A ruleset can require each as `<calling job> / <job>`, such as `Unit / linux`. `Report` succeeds even when variants
  fail, so a ruleset that requires only `Unit / Report` lets a failing pull request merge.
- Jobs named `<job> valgrind`, which also run between `Plan` and `Report`. Each runs the tests of its rows with
  `memcheck` under valgrind, and leaves out the rows with `test: false`. A file with `valgrind-job: false` has no such
  job.
- For a pull request run, a comment on the pull request, replaced at each run, which contains:
  - the number of passing variants
  - a table per job, with a line per row and a column per configuration
  - the failures, each listed once with the variants where it occurs, the compiler or test output, and the commands
    that reproduce it
- The same report in the run summary, and an artifact `arch-job-<job>` per job, which contains the logs of its
  variants. Spaces in the job name become `-` in the artifact name.
- On a pull request below the top of a stack, the jobs between `Plan` and `Report` run on the `Plan` runner without a
  container and skip their checkout, build, and tests, unless the pull request has the `ci:full` label. `Plan` still
  reads the files, each check passes under the name a ruleset requires, and `Report` is skipped.

## Pull requests from forks

The token of a pull request from a fork cannot write, so `Report` uploads its comment as the artifact `arch-comment`
instead. `architectures-comment.yml` posts that comment when a workflow of the project calls it, once the workflow
that calls `architectures.yml` completes:

```yaml
on:
  workflow_run:
    workflows: [Unit Tests]
    types: [completed]

jobs:
  comment:
    name: Comment
    permissions:
      actions: read
      pull-requests: write
    uses: jfalcou/copacabana/.github/workflows/architectures-comment.yml@b008ece7487f0fad697b08ed5d586df9cc22b587 # v10.1.0
```

The calling workflow runs from the default branch, and `architectures-comment.yml` finds the open pull request whose
head is the branch and the commit of the run. Without it, the results of a fork remain in the run summary.

## Notes

- The rows of a job share their source tree, so builds that write into their sources must use `slots: 1`.
- The rows of a job must share their image and runner. Otherwise, `Plan` fails and prints both values. It also fails
  if a key has the wrong type (a `slots` that is not a number, for example), if two rows or two jobs share a name, or if
  two files name the same job.
- All files go in a single call, since a second call would replace the comment of the first.
- Windows rows require [`matrix.yml`](@ref matrix-workflow), since the jobserver exists only on POSIX systems.
