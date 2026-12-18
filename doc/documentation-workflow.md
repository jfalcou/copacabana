# Documentation workflow {#documentation-workflow}

`documentation.yml` builds a project's Doxygen site, deploys it to `gh-pages` after a push or a dispatch, and fails
a pull request if Doxygen prints a warning.

```yaml
on:
  push:         { branches: [main] }   # builds and deploys
  pull_request: { branches: [main] }   # reports the warnings, deploys nothing
  workflow_dispatch:                   # builds and deploys on demand

permissions:
  contents: write                      # the deployment writes gh-pages

jobs:
  documentation:
    uses: jfalcou/copacabana/.github/workflows/documentation.yml@b008ece7487f0fad697b08ed5d586df9cc22b587 # v10.1.0
    with:
      project: mylib
      image: ghcr.io/jfalcou/compilers:doc-v1
```

## Parameters

| Name | Default | Effect |
|---|---|---|
| `project` | required | lowercase project identifier, used in the target name `<project>-doxygen` and, in uppercase, in the options `<PROJECT>_BUILD_TEST=OFF` and `<PROJECT>_BUILD_DOCUMENTATION=ON` |
| `image` | required | build container, with a C++ compiler, CMake, Ninja, Doxygen, git, and gcovr for coverage, all in `ghcr.io/jfalcou/compilers:doc-v1` |
| `directory` | `.` | source directory of the CMake project, relative to the repository root |
| `deploy-options` | none | space-separated `-D` options, passed only to the configure step of a deployment |
| `coverage` | `false` | whether a coverage report is built and deployed under `coverage/` |
| `min-parsed-files` | `10` | `Doxygen warnings` fails if Doxygen reads fewer distinct headers and Markdown pages than this |
| `timeout` | `120` | maximum duration of a job, in minutes |

## Preconditions

The project declares the option `<PROJECT>_BUILD_DOCUMENTATION` and a target `<project>-doxygen` that writes the site
to `doc/` in the build directory.
[`copa_setup_doxygen`](@ref copa_setup_doxygen) creates this target, with that directory as its `DESTINATION`:

@snippet documentation-workflow/CMakeLists.txt workflow

`copa_setup_doxygen` defines `DOXYGEN_ASSETS` and runs Doxygen in the project's `doc/` directory, where Doxygen reads
`Doxyfile`. The shared settings, which the project's `Doxyfile` includes last, set the project name and the output
directory, and make Doxygen read the inputs recursively:

@snippet mylib/doc/Doxyfile doxyfile

`<PROJECT>_BUILD_TEST` may stay undeclared, and CMake then warns about an unused variable. The workflow also requires:

- `contents: write` in the permissions of the calling workflow or job
- `QUIET`, `WARNINGS`, `WARN_AS_ERROR`, and `WARN_LOGFILE` at their Doxygen defaults. The workflow reads the warnings
  and the file count from the console output, and `WARN_AS_ERROR` would stop a deployment.
- if `coverage` is `true`, a CMake project at the repository root, even when `directory` is set, with a `gcc-coverage`
  preset and the `<project>-coverage-report` target that [`copa_setup_coverage`](@ref copa_setup_coverage) creates

## Results

- On a push or a dispatch, the job configures the project into `build` at the repository root, even when `directory`
  is set, and [actions-gh-pages](https://github.com/peaceiris/actions-gh-pages) deploys `build/doc` to `gh-pages`. With
  its default settings, actions-gh-pages replaces the files on `gh-pages` and adds `.nojekyll`. A dispatch deploys the
  branch or tag it was run from.
- If `coverage` is `true`, `coverage/index.html` and `coverage/badge.json` are deployed beside the site. The badge is a
  [shields.io endpoint](https://shields.io/badges/endpoint-badge) that shows the line rate.
- For a pull request, `Doxygen warnings` reports at most ten annotations, which is GitHub's limit for a step's
  warnings, and at most fifty lines of warnings in the job summary. The full log is uploaded as the artifact
  `doxygen-log`, kept seven days.
- On a pull request below the top of a stack, `Doxygen warnings` is skipped unless the pull request has the `ci:full`
  label, which takes effect at the next push.

The first deployment creates `gh-pages`. Then enable Pages in the repository settings, with the root of `gh-pages` as
the source.

## Notes

- Deployment and report are separate jobs, so a warning does not stop a deployment.
- `Doxygen warnings` fails if a warning has a `$file:$line:` prefix or if it concerns the configuration. Only the
  prefixed warnings get annotations, and only with the default `WARN_FORMAT`.
- `Doxygen warnings` also fails on three faults that Doxygen does not report, which `tools/doxygen_pages.py` finds in
  the main page, the Markdown pages, and the groups of `build/doc`:
  - a page under twenty words, such as a main page that has lost its `@mainpage`.
  - a link whose text is a name with `_` or `::`, and whose target has another name.
  - a `@ref`, `\ref`, `](@`, or `] "` outside the code, which Doxygen left as written.
- If the coverage build fails, nothing is deployed. The report and the site are deployed together, since each deployment
  replaces the contents of `gh-pages`.
- The workflow has no `concurrency` group. A calling workflow may declare one.
