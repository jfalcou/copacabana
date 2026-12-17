# Sanitizers workflow {#sanitizers-workflow}

`sanitizers.yml` builds and runs a project's tests under AddressSanitizer and UndefinedBehaviorSanitizer, once with gcc
and once with clang.

```yaml
jobs:
  sanitizers:
    name: Sanitizers
    uses: jfalcou/copacabana/.github/workflows/sanitizers.yml@b008ece7487f0fad697b08ed5d586df9cc22b587 # v10.1.0
    with:
      image: ghcr.io/jfalcou/compilers:minimal-v1
      build-targets: mylib-test        # optional, the targets of the build preset otherwise
```

## Parameters

| Name | Default | Effect |
|---|---|---|
| `image` | required | full reference of the container image of both jobs |
| `build-targets` | none | targets of `cmake --build`, separated by spaces, or the build preset's targets if empty |
| `test-targets` | none | regular expression for `ctest -R`, or every test if empty |
| `timeout` | `120` | minutes a job may take |

## Description

Each job configures its preset, then builds and tests its `Debug` configuration. A non-empty `build-targets` adds
`--target` to the build, and a non-empty `test-targets` adds `-R` to `ctest`. Since `ctest` runs with
`--no-tests=error`, a `test-targets` expression that matches no test fails the job. For the gcc job, with the default
values, the commands are:

```sh
cmake --preset gcc-sanitize
cmake --build --preset gcc-sanitize --config Debug --parallel 2
ctest --preset gcc-sanitize --build-config Debug -j 2 --output-on-failure --no-tests=error
```

## Preconditions

- The project has configure, build, and test presets named `gcc-sanitize` and `clang-sanitize`, which
  `tools/new-project.py` writes among the [presets](@ref presets) of a new project.
- Each configure preset turns on the option that guards the project's call to
  [`copa_setup_sanitizers`](@ref copa_setup_sanitizers) with `ENABLE_ASAN` and `ENABLE_UBSAN`.
- The image provides gcc, clang, CMake, and the generator of the presets.

## Results

- Two jobs, `gcc (ASan+UBSan)` and `clang (ASan+UBSan)`, on `ubuntu-latest`. When one job fails, the other goes on.
  A ruleset can require each as `<calling job> / <job>`, such as `Sanitizers / gcc (ASan+UBSan)`.
- A sanitizer error fails its test.
- On a pull request below the top of a stack, both jobs run without a container and skip their steps, unless the pull
  request has the `ci:full` label. Each check passes under the name a ruleset requires.

## Notes

- Under a single-config generator, `--config Debug` has no effect and the preset sets the build type. The presets of a
  new project use `Ninja Multi-Config`.
- TSan and MSan are left out, since neither combines with ASan. Run them from [`matrix.yml`](@ref matrix-workflow), in
  rows with dedicated presets.
