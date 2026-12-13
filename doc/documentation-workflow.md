# Documentation workflow {#documentation-workflow}

`documentation.yml` builds the Doxygen site of a project, deploys it to `gh-pages` after a push or a dispatch, and fails
a pull request if Doxygen prints a warning.

```yaml
on:
  push:         { branches: [main] }   # builds and deploys
  pull_request: { branches: [main] }   # reports the warnings, deploys nothing
  workflow_dispatch:                   # builds and deploys without a commit

permissions:
  contents: write                      # the deployment writes gh-pages

jobs:
  documentation:
    uses: jfalcou/copacabana/.github/workflows/documentation.yml@39bc073d522268fd195ba150b67787276d3554d2 # v10.0.0
    with:
      project: mylib
      image: ghcr.io/jfalcou/compilers:doc-v1
```

## Inputs

| Name | Default | Effect |
|---|---|---|
| `project` | required | lowercase identifier of the project, which gives the target `<project>-doxygen` and, in uppercase, the options `<PROJECT>_BUILD_TEST=OFF` and `<PROJECT>_BUILD_DOCUMENTATION=ON` |
| `image` | required | container of the build, with a C++ compiler, CMake, Ninja, Doxygen, git, and gcovr for the coverage, all in `ghcr.io/jfalcou/compilers:doc-v1` |
| `directory` | `.` | source directory of the CMake project, relative to the repository root |
| `deploy-options` | none | `-D` options separated by spaces, added to the configure of a deployment only |
| `coverage` | `false` | coverage report built and deployed under `coverage/` |
| `min-parsed-files` | `10` | fewest headers and Markdown pages read, each counted once, under which `Doxygen warnings` fails |
| `timeout` | `120` | minutes a job may take |

## Requirements

The project declares the option `<PROJECT>_BUILD_DOCUMENTATION` and a target `<project>-doxygen` that writes the site
to `doc/` of the build directory.
[`copa_setup_doxygen`](@ref copa_setup_doxygen) creates this target, with that directory as its `DESTINATION`:

@snippet documentation-workflow/CMakeLists.txt workflow

`copa_setup_doxygen` runs Doxygen in `doc/` of the project, where it reads `Doxyfile`, and defines `DOXYGEN_ASSETS`.
The shared settings, which are included last, set the project name, the output directory, and the recursive reading of
inputs:

@snippet mylib/doc/Doxyfile doxyfile

`<PROJECT>_BUILD_TEST` may stay undeclared, at the cost of a CMake warning on an unused variable. The other
requirements are:

- `contents: write` in the permissions of the calling workflow or of the calling job
- `QUIET`, `WARNINGS`, `WARN_AS_ERROR`, and `WARN_LOGFILE` left to their Doxygen defaults, since warnings and file
  counts are read from console output, and a deployment would stop if `WARN_AS_ERROR` were set
- if `coverage` is `true`, a CMake project in the repository root, whatever `directory` is, which has a `gcc-coverage`
  preset and the target `<project>-coverage-report` of [`copa_setup_coverage`](@ref copa_setup_coverage)

## Results

- When a branch is pushed or a run is dispatched, the project is configured into `build` in the repository root,
  whatever `directory` is, and `build/doc` is deployed to `gh-pages` by
  [actions-gh-pages](https://github.com/peaceiris/actions-gh-pages). Its defaults apply: files of `gh-pages` are
  replaced, and `.nojekyll` is added. A dispatch deploys the branch or tag it was run from.
- If `coverage` is `true`, `coverage/index.html` and `coverage/badge.json` are deployed beside the site. The badge is a
  [shields.io endpoint](https://shields.io/badges/endpoint-badge) that shows the line rate.
- For a pull request, the job `Doxygen warnings` fails if Doxygen prints a warning, and gives:
  - ten annotations at most, which is the limit of GitHub for warnings of a step
  - fifty lines of warnings at most in the job summary
  - the whole log as an artifact, `doxygen-log`, kept for seven days
- If the pull request belongs to a stack, `Doxygen warnings` is skipped unless the pull request is the top of the stack
  or has the label `ci:full`, which takes effect at the next push.

`gh-pages` is created by the first deployment. Pages must then be enabled in the repository settings, with the root of
that branch as its source.

## Notes

- Deployment and report are separate jobs, so a warning does not stop a deployment.
- `Doxygen warnings` fails if a warning has a `$file:$line:` prefix or if it concerns the configuration. Annotations are
  given for the former only, and only if `WARN_FORMAT` has its default value.
- If the coverage build fails, nothing is deployed. The report and the site are deployed together, since each deployment
  replaces the content of `gh-pages`.
- The workflow has no `concurrency` group. A calling workflow may declare one.
