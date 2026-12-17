# Pre-commit workflow {#precommit-workflow}

`precommit.yml` runs `pre-commit run --all-files` on the repository, in a job without a container. Every parameter has
a default:

```yaml
jobs:
  precommit:
    name: Meta Checks
    uses: jfalcou/copacabana/.github/workflows/precommit.yml@b008ece7487f0fad697b08ed5d586df9cc22b587 # v10.1.0
```

## Parameters

| Name | Default | Effect |
|---|---|---|
| `python-version` | `3.14` | Python version the hooks run under, installed by `actions/setup-python` |
| `pre-commit-version` | `4.6.2` | `pre-commit` release to install |
| `timeout` | `120` | minutes the job may take |

## Description

The default of `python-version` is a fixed minor version, since `3.x` would select a new Python release before the
wheels of `pre-commit` and its dependencies exist for it.

The job checks out the repository, installs Python and `pre-commit`, then runs the commands below.
`--only-binary ":all:"` installs only wheels, so no dependency of `pre-commit` runs a setup script:

```sh
pip install --only-binary ":all:" pre-commit==4.6.2
pre-commit run --all-files --show-diff-on-failure --color=always
```

## Preconditions

The repository has a [`.pre-commit-config.yaml`](https://pre-commit.com/#adding-pre-commit-plugins-to-your-project) at
its root. `tools/new-project.py` writes this file, and [`copa_setup_precommit_hooks`](@ref copa_setup_precommit_hooks)
declares a target that installs its hooks in a local clone.

## Results

- One job, `Pre-commit`, on `ubuntu-latest`, which fails if a hook fails or modifies a file. Its log shows the diff of
  the modified files.
- On a pull request below the top of a stack, the job skips its steps unless the pull request has the `ci:full` label.
  Its check passes under the name a ruleset requires.

## Notes

- In a new project, the calling job is named `Meta Checks`, so the check's context is `Meta Checks / Pre-commit`.
  Renaming the calling job or the `Pre-commit` job changes the context, and a ruleset that still requires the old
  context then blocks every merge without any failed check.
- The `ci.yml` of a new project calls this workflow, and its matrix jobs list it in their `needs:`.
- No cache is kept between runs, so each run installs the environment of every hook. When a hook passes locally and
  fails in the job, or the reverse, the cause is either the local `pre-commit` cache (`pre-commit clean`
  empties it) or the installed git hook, which checks only the staged files.
