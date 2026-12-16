# Coverage workflow {#coverage-workflow}

`coverage.yml` runs a project's tests with gcc coverage instrumentation.

It writes the coverage rates to the job summary and uploads the HTML report as an artifact.

```yaml
jobs:
  coverage:
    name: Coverage
    uses: jfalcou/copacabana/.github/workflows/coverage.yml@39bc073d522268fd195ba150b67787276d3554d2 # v10.0.0
    with:
      project: mylib
      image: ghcr.io/jfalcou/compilers:doc-v1
      min-coverage: 90                 # optional, fails the job under this line rate
```

## Parameters

| Name | Default | Effect |
|---|---|---|
| `project` | required | lowercase project name, used in the target `<project>-coverage-report` and the title of the summary |
| `image` | required | full reference of the job's container image |
| `build-targets` | none | targets of `cmake --build`, separated by spaces, or the build preset's targets if empty |
| `min-coverage` | `0` | line rate, in percent, under which the job fails |
| `runs-on` | `ubuntu-latest` | runner label, or list of labels in JSON, such as `["self-hosted", "x64"]` |
| `parallel` | `2` | number of parallel compilations |
| `timeout` | `120` | minutes the job may take |

## Description

The job configures the `gcc-coverage` preset and builds its `Debug` configuration. It then builds the target
`<project>-coverage-report`, which runs the tests and writes the gcovr report.

A non-empty `build-targets` adds `--target` to the first build.

For a project named `mylib`, with the default values, the commands are:

```sh
cmake --preset gcc-coverage
cmake --build --preset gcc-coverage --config Debug --parallel 2
cmake --build build/gcc-coverage --config Debug --target mylib-coverage-report
```

## Preconditions

- The project has configure and build presets named `gcc-coverage`, whose binary directory is `build/gcc-coverage`.
- The configure preset turns on the option that guards the project's call to
  [`copa_setup_coverage`](@ref copa_setup_coverage), which instruments the test interface target and creates
  `<project>-coverage-report`.
- The image provides gcc, a `gcov` of the same major version, CMake, the preset's generator, gcovr 7, and Python 3,
  as `ghcr.io/jfalcou/compilers:doc-v1` does.

## Results

- One job, `Coverage`. Its summary, titled `Coverage of include/<project>`, has a table with one row each for the
  lines, the functions, and the branches. The columns give the covered count, the total, the rate in percent, and a
  bar of twenty characters. Below the table, a collapsed section lists the rates of each header, lowest line rate
  first.
- The artifact `coverage-report`, which contains the HTML report and `summary.json`.
- The job fails if the line rate is under `min-coverage`. It also fails if no line was measured, and its summary then
  says `No line was measured.` The artifact is uploaded after the summary step, so a run that fails in that step
  uploads no report.
- A ruleset can require the job as `<calling job> / <job>`, such as `Coverage / Coverage`.
- On a pull request below the top of a stack, the job is skipped unless the pull request has the `ci:full` label. A
  [skipped job](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/troubleshooting-required-status-checks#handling-skipped-but-required-checks)
  reports a success to a ruleset.

## Notes

- A header has the rate `n/a` instead of `0%` for a metric with nothing to measure, such as the branches of a header
  without any.
- The workflow uses gcc only, since a coverage tool reads only the notes files of a compiler of the same major
  version, and gcc is installed with its `gcov`.
- A failed test fails the build of the report, so the job fails before it writes its summary.
- No line is measured unless a unit that links the instrumented interface target includes a header under the `FILTER`
  of `copa_setup_coverage` (`include/<project>/` by default).
- The `coverage` parameter of [`documentation.yml`](@ref documentation-workflow) builds a separate report for the site,
  since each deployment replaces the content of `gh-pages`. `min-coverage` does not apply to that report.
