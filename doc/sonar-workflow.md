# Sonar workflow {#sonar-workflow}

`sonar.yml` analyzes a project on [SonarQube Cloud](https://www.sonarsource.com/products/sonarqube/cloud/) after a push
and for each pull request, without a secret stored in the repository. With `--sonar`, `tools/new-project.py` writes
this call and the analysis settings:

```yaml
on:
  push:         { branches: [main] }   # analyzes the branch
  pull_request: { branches: [main] }   # analyzes the changed lines

jobs:
  sonar:
    name: Sonar
    permissions:
      contents: read
      id-token: write                  # exchanged for a token of SonarQube Cloud
    uses: jfalcou/copacabana/.github/workflows/sonar.yml@b008ece7487f0fad697b08ed5d586df9cc22b587 # v10.1.0
```

## Parameters

| Name | Default | Effect |
|---|---|---|
| `runs-on` | `ubuntu-latest` | runner of the analysis, as a label or as a list of labels in JSON |
| `timeout` | `30` | minutes the job may take |

## Preconditions

On SonarQube Cloud, the repository is imported as a project from GitHub, and Secretless analysis for GitHub Actions
is enabled in the organization settings. Automatic Analysis is turned off in the Analysis Method of the project, since
SonarQube Cloud refuses an analysis from a workflow while it is on.

In the repository, the calling job grants `contents: read` and `id-token: write`. A `sonar-project.properties` file in
the root directory contains the analysis settings, without the organization and the project key, which come with the
token. The settings exclude images, which SonarQube Cloud would read as text, and coverage, since the workflow sends no
report:

```properties
sonar.sources=.
sonar.exclusions=**/*.png
sonar.coverage.exclusions=**/*
```

## Results

- After a push, SonarQube Cloud updates the findings of the branch.
- For a pull request, SonarQube Cloud adds a separate check named `SonarCloud Code Analysis`, which fails with the
  quality gate. The `Analysis` job fails only if the analysis cannot run.
- For a pull request from a fork, `Analysis` is skipped, since GitHub gives it no token.
- Every pull request of a stack is analyzed, the lower ones included.

## Notes

- C++ files are analyzed without a build, so the job needs no compiler.
- The workflow has no `concurrency` group. A calling workflow may declare one.
- To ignore a rule in some files, add a filter to `sonar-project.properties`. The following filter ignores
  `cpp:S5945` in one header:

  ```properties
  sonar.issue.ignore.multicriteria=array
  sonar.issue.ignore.multicriteria.array.ruleKey=cpp:S5945
  sonar.issue.ignore.multicriteria.array.resourceKey=include/mylib/literals.hpp
  ```
