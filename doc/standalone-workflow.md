# Standalone workflow {#standalone-workflow}

`package-standalone.yml` generates a project's single header and commits it to the `standalone` branch of its
repository. A project calls it on each push to `main` and by hand:

```yaml
on:
  push: { branches: [main] }
  workflow_dispatch:

jobs:
  standalone:
    name: Standalone
    permissions:
      contents: write                  # pushes to standalone
      pull-requests: write
    uses: jfalcou/copacabana/.github/workflows/package-standalone.yml@b008ece7487f0fad697b08ed5d586df9cc22b587 # v10.1.0
    with:
      project: mylib
      image: ghcr.io/jfalcou/compilers:minimal-v1
```

## Parameters

| Name | Default | Effect |
|---|---|---|
| `project` | required | lowercase project name, used in the options `<PROJECT>_BUILD_TEST=OFF` and `<PROJECT>_BUILD_DOCUMENTATION=OFF`, the target `<project>-standalone`, and the header `<project>.hpp` |
| `image` | required | full reference of the job's container image |
| `deploy-options` | none | extra `-D` options for the configure step, separated by spaces |
| `compile-options` | `-std=c++20` | options of the `g++` call that compiles the header, separated by spaces |
| `timeout` | `120` | minutes the job may take |

## Description

The job configures the project into `build` with Ninja, with the tests and documentation turned off, and builds the
`<project>-standalone` target. If the header does not compile, the job fails. It then checks out `standalone`, copies
`build/<project>.hpp` to the root of that branch, and commits it with `--allow-empty`, so every run adds a commit, even
when the header is unchanged.

The commit author is `<PROJECT> Standalone Generator`, with the email `<project>@nowhere.com`.
[github-push-action](https://github.com/ad-m/github-push-action) pushes the commit with the run's `GITHUB_TOKEN`. For a
project named `mylib`, the commands before the push are:

```sh
cmake -S . -B build -G Ninja -DMYLIB_BUILD_TEST=OFF -DMYLIB_BUILD_DOCUMENTATION=OFF
cmake --build build --target mylib-standalone
printf '#include "mylib.hpp"\n' | g++ -std=c++20 -fsyntax-only -I build -x c++ -
git fetch origin
git checkout standalone
cp build/mylib.hpp mylib.hpp
git add mylib.hpp
git commit --allow-empty -m "Latest MYLIB standalone"
```

## Preconditions

- The project has the target `<project>-standalone`, which is the default target name of
  [`copa_setup_standalone`](@ref copa_setup_standalone). With the arguments below, `copa_setup_standalone` generates
  `<project>.hpp` at the root of the build directory from `include/<project>/<project>.hpp`. The target exists only
  if CMake finds a Python interpreter at configure time:

  @snippet packaging/CMakeLists.txt standalone

- The `standalone` branch exists before the first run, since the job checks it out but does not create it. From a
  clean checkout, these commands create it:

  ```sh
  git checkout --orphan standalone
  git rm -rf --quiet .
  git commit --allow-empty -m "Standalone header"
  git push origin standalone
  ```

- The calling job grants `contents: write` and `pull-requests: write`, which the workflow's job declares.
- The image provides `g++`, CMake, Ninja, Python 3, and git.

## Results

- One job, `package-standalone`, on `ubuntu-latest`.
- One commit on `standalone` per run, with the message `Latest <PROJECT> standalone` and `<project>.hpp` at the root
  of the branch.

## Notes

- Since the header is generated with the tests and documentation turned off, a project whose tests or documentation
  fail to configure still publishes its header.
- Do not call this workflow on `pull_request`, since a call on a pull request would publish the code under review.
- For a GitHub remote, `tools/new-project.py` writes this call as `.github/workflows/package-standalone.yml`, and
  `--no-standalone` leaves it out.
