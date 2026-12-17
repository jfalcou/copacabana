# Image action {#image-action}

The `image` action builds a project's Docker image and publishes it on GHCR. The image is a base image with the project
installed from its checkout and changed by two optional scripts, `setup` and `finish`.

```yaml
name: Docker Image
on:
  push:
    branches: [main]
  workflow_dispatch:

concurrency:
  group: image-${{ github.ref }}
  cancel-in-progress: true

permissions:
  contents: read
  packages: write

jobs:
  image:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: jfalcou/copacabana/.github/actions/image@b008ece7487f0fad697b08ed5d586df9cc22b587 # v10.1.0
        with:
          project: mylib
          setup: docker/setup.sh
          finish: docker/finish.sh
```

## Parameters

| Name | Default | Effect |
|---|---|---|
| `project` | required | lowercase project name, used as the name of the image's user and, in uppercase, in the CMake option names |
| `image` | `ghcr.io/<owner>/<project>` | image to publish, with the repository owner in lowercase |
| `base` | `ghcr.io/jfalcou/compilers:v11` | image to start from |
| `directory` | `.` | project root in the checkout, used as the build context |
| `setup` | none | bash script run before the sources are mounted, relative to `directory` |
| `finish` | none | bash script run after the install, relative to `directory`, which is its working directory |
| `cmake-args` | none | additional configure arguments |
| `push` | `true` | whether the image is published: `false` only builds it |
| `keep-on-runner` | `false` | whether the image is also loaded into the runner's Docker, under its tags |

## Description

The image is built in the following order:

- The setup script, if given, runs first, in the base image. A missing script fails the step.
- A user `<project>` is created, with its home directory `/home/<project>`.
- The project is configured with Ninja, `<PROJECT>_BUILD_TEST=OFF`, `<PROJECT>_BUILD_DOCUMENTATION=OFF`, and
  `cmake-args` split on spaces. `cmake --install` then installs it into `/usr/local`, the default prefix, without a
  build step.
- The finish script, if given, runs in the source directory, with `COPA_HOME` set to the user's home directory. A
  missing script fails the build.
- The user owns its home directory, which is the working directory of the image.

## Preconditions

- The calling job grants `packages: write`, for the push to GHCR.
- The base image runs as root and has bash, CMake, Ninja, `useradd`, and what the configure step of the project needs,
  such as a C++ compiler, or git for CPM dependencies.
- The project installs without a build, as a header-only library does, since `cmake --install` runs right after the
  configure step.

## Results

- The image is tagged with the commit hash, shortened to 7 characters. Builds of the default branch add `latest` and
  `YYYY.MM.DD`, the UTC date, and a later build on the same day moves the date tag.
- With `keep-on-runner: true`, the image is also in the runner's Docker, where a later step of the job can use it
  without a pull, even with `push: false`.

## Notes

- The setup script is the only file in its step, which comes before the sources, so its layer stays cached across
  commits. Use this script to install what the base image lacks, such as a tool that must be downloaded and verified.
- The finish script writes into a mount of the sources, where its changes are discarded. Use this script to copy into
  the image the files the install leaves out, and to run a smoke test. If this script fails, the build fails and
  nothing is pushed.
- The sources and the setup script are mounted for their step and never copied, so no layer of the pushed image
  contains them, `.git` included.
- The layers are kept in the GitHub Actions cache, since a cache tag on GHCR would show as the package's newest image.
- The label `org.opencontainers.image.source` names the package's repository.
- The image is built for the runner's platform and pushed only to GHCR, with the job's `GITHUB_TOKEN`.
  With `push: false`, no login happens, and `packages: write` is unnecessary.
