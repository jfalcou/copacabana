Testing SAMPLE {#testing}
==============

# Writing the testing page {#testing-writing}

- Explain how a contributor builds and runs the **SAMPLE** tests, and where a new test goes.
- Name the library's test framework, when it has one, and link its documentation.
- Add each CMake option the library declares to the options table, with its default and its effect.
- Give each benchmark suite or device test its own section, with the commands that build and run it.
- Remove these guidelines once the page describes the library's tests.

# Running the tests {#testing-run}

The tests build and run from the repository root:

```bash
cmake -S . -B build -G Ninja
cmake --build build --target sample-test
ctest --test-dir build
```

The tests are outside the default target, so `cmake --build build` alone builds none of them.

`ctest -R` runs the tests whose name matches a regular expression, as in
`ctest --test-dir build -R unit.interval.exe`.

The presets in `CMakePresets.json` are listed by `cmake --list-presets`, and there is one per compiler and
configuration. `cmake --preset gcc-sanitize` configures the build tree `build/gcc-sanitize`, and each preset has its
tree under `build/`.

# CMake options {#testing-options}

The build takes these CMake options:

| Option | Default | Effect |
|---|---|---|
| `SAMPLE_BUILD_TEST` | `ON` in the top-level project, `OFF` in a subproject | builds the tests |
| `SAMPLE_BUILD_DOCUMENTATION` | `OFF` | adds the target `sample-doxygen` |
| `SAMPLE_ENABLE_SANITIZERS` | `OFF` | builds the tests with ASan and UBSan |
| `SAMPLE_ENABLE_COVERAGE` | `OFF` | adds the target `sample-coverage-report` |
| `SAMPLE_COMPILE_COST` | `OFF` | measures the peak memory and the CPU time that each test takes to compile |
| `SAMPLE_EXTERNAL_DEPENDENCIES` | `OFF` | takes the installed dependencies, and **COPACABANA** from `COPACABANA_SOURCE_DIR`, without fetching them |

Options are passed on the configure line, as in `cmake -S . -B build-sanitize -G Ninja -DSAMPLE_ENABLE_SANITIZERS=ON`.

# Test layout {#testing-layout}

The `test` directory has four kinds of tests:

- `test/unit`: each source file is compiled to the test program `unit.<file>.exe`. A `static_assert` checks a
  constant expression while the file compiles, and `main` returns a nonzero value when one of its checks fails.
- `test/doc`: each source file is an example that a page shows with `@godbolt`, compiled to the program
  `doc.<file>.exe`.
- `test/failure`: each source file is a program that must not compile. Its test `failure.<file>.exe` passes when the
  build fails with each diagnostic of its `// build error:` lines, and a `// build error-gcc:` or
  `// build error-clang:` line applies to that compiler alone.
- `test/integration`: the projects that the integration workflow builds. Each gets **SAMPLE** in one of three ways:
  by CPM, by FetchContent, or as an installed package.

A source file added to `test/unit`, `test/doc`, or `test/failure` becomes a test at the next build, which collects
the `.cpp` files of these directories again. A unit test source file begins with the license banner, as
`test/unit/interval.cpp` does:

@include unit/interval.cpp
