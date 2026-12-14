# Sonar workflow {#sonar-workflow}

`sonar.yml` analyzes a project on [SonarQube Cloud](https://www.sonarsource.com/products/sonarqube/cloud/) after a push
and for each pull request, without a secret stored in the repository.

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
    uses: jfalcou/copacabana/.github/workflows/sonar.yml@main
```

`tools/new-project.py` writes this call and the settings of the analysis if `--sonar` is passed.

## Inputs

| Name | Default | Effect |
|---|---|---|
| `runs-on` | `ubuntu-latest` | runner of the analysis, as a label or as a list of labels in JSON |
| `timeout` | `30` | minutes the job may take |

## Requirements

On SonarQube Cloud:

- the repository is imported as a project, from GitHub
- Secretless analysis for GitHub Actions is enabled in the settings of the organization
- Automatic Analysis is turned off in the Analysis Method of the project, since an analysis by a workflow is refused
  while it is on

In the repository:

- `contents: read` and `id-token: write` are in the permissions of the calling job
- `sonar-project.properties`, in the root directory, has the settings of the analysis

These settings leave out images, which are read as text, and the coverage, for which the workflow sends no report:

```properties
sonar.sources=.
sonar.exclusions=**/*.png
sonar.coverage.exclusions=**/*
```

The organization and the key of the project come with the token, and are not needed in this file.

## Results

- After a push, the findings of the whole branch are updated on SonarQube Cloud.
- For a pull request, SonarQube Cloud adds its own check, `SonarCloud Code Analysis`, which fails if the quality gate
  does. The job `Analysis` fails only if the analysis cannot run.
- For a pull request from a fork, `Analysis` is skipped, since GitHub gives no token to it.
- Each pull request of a stack is analyzed, whatever its position.

## Notes

- A rule can be ignored in some files by a filter in `sonar-project.properties`. This one ignores the rule `cpp:S5945`
  in one header:

```properties
sonar.issue.ignore.multicriteria=array
sonar.issue.ignore.multicriteria.array.ruleKey=cpp:S5945
sonar.issue.ignore.multicriteria.array.resourceKey=include/mylib/literals.hpp
```

- C++ files are analyzed without a build, so the job needs no compiler.
- The workflow has no `concurrency` group. A calling workflow may declare one.
