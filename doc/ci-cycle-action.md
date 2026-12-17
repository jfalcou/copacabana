# CI cycle action {#ci-cycle-action}

The `ci-cycle` action reports the wall time of the CI cycle of a commit on its pull request once every unit workflow of
the commit has ended.

A unit workflow is a workflow whose name contains the text of the `workflow` parameter.

A cycle runs from the creation of the first unit workflow run to the end of the last job.

A project adds this workflow for a unit workflow named `Unit Tests`:

```yaml
name: CI Cycle
on:
  workflow_run:
    workflows: [Unit Tests]
    types: [completed]

concurrency:
  group: ci-cycle-${{ github.event.workflow_run.head_sha }}
  cancel-in-progress: true

permissions:
  actions: read
  contents: write
  pull-requests: write

jobs:
  cycle:
    if: github.event.workflow_run.conclusion != 'cancelled'
    runs-on: ubuntu-latest
    steps:
      - uses: jfalcou/copacabana/.github/actions/ci-cycle@39bc073d522268fd195ba150b67787276d3554d2 # v10.0.0
        with:
          sha: ${{ github.event.workflow_run.head_sha }}
          pr: ${{ github.event.workflow_run.pull_requests[0].number }}
```

## Parameters

| Name | Default | Effect |
|---|---|---|
| `sha` | required | commit whose cycle is reported |
| `pr` | none | pull request to comment on, no comment if empty |
| `workflow` | `Unit Tests` | text that every unit workflow name contains |
| `token` | `github.token` | token that reads the runs, pushes the chart, and writes the comment |

## Description

The caller runs each time a unit workflow ends.

Every run writes a job summary, marked `so far` while a job is still running. Only the run that finds no job running
pushes the chart and writes the comment.

The caller skips its run when the unit workflow that starts it was cancelled.

When the last attempt of a unit workflow was cancelled, for example by a newer push, the runs started by the other
unit workflows of the commit push no chart and write no new comment. Their summaries say that the cycle was cancelled.

A rerun is a separate cycle, reported after the original one, whose figures stay unchanged.

Reruns that overlap in time form a single rerun. The jobs that a partial rerun carries over count in the cycle where
they ran.

Each comment names a workflow by the part of its name that follows the `workflow` text, such as `x86` for
`MYLIB - Unit Tests x86`, or by its full name if nothing follows.

The trigger lists every unit workflow by its full name, since `workflow_run` matches whole names.

## Preconditions

- The calling job grants `actions: read`, `contents: write` for the `ci-cycle` branch, and `pull-requests: write` for
  the comment.
- The runner, or its container, provides Python 3.10 or later, git, and curl.
- If `gh` is missing, as in the jfalcou/compilers images, the action downloads its x86-64 Linux build into
  `/usr/local`, so the user of the job needs write access there.

## Results

- A job summary with the wall time of the cycle and, for each unit workflow, its result, the minute of the cycle at
  which it ended, and its longest job.
- A chart of every job, grouped by the last label of its runner, as `<sha>.svg` on the `ci-cycle` branch, and
  `<sha>-rerun-<k>.svg` for rerun `k`. The action creates a missing `ci-cycle` branch.
- A comment on the pull request with a table of the same figures for each cycle of the commit, each followed by its
  chart.

## Notes

- The trigger is in the calling project, since `workflow_run` names the workflows of that project.
- GitHub reads a `workflow_run` trigger only from the default branch, so a caller added in a pull request reports
  nothing before the merge.
- A later report, for the same commit or a newer one, edits the existing comment if that comment is among the first
  100 of the pull request, and posts a new comment otherwise. The images in the comment link to the `ci-cycle` commit that
  contains each chart, so a report after a rerun changes their URLs.
- For a pull request from a fork, GitHub gives `workflow_run` no pull request, so `pr` is empty and the report has no
  comment.
- Two callers that push their charts at the same time can conflict: the later push is refused, and its comment is not
  written.
- To report a cycle again, give the caller a `workflow_dispatch` trigger with the inputs `sha` and `pr`, and pass
  `github.event.workflow_run.head_sha || inputs.sha` as `sha` and in the concurrency group, with the matching
  expression for `pr`.
- `tools/ci_cycle.py <owner>/<name> <pull request or commit> --svg cycle.svg` prints every cycle and draws the chart of
  each, as `cycle.svg` and `cycle-rerun-<k>.svg`. It needs Python 3.10 or later and an authenticated `gh`. It draws no
  chart if the last attempt of a unit workflow was cancelled.
