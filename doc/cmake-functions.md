# CMake functions {#cmake-functions}

`copacabana.cmake` declares the CMake functions of **COPACABANA**. A project may call any part of them.

| Function | Effect |
|---|---|
| [copa_project_version](@ref copa_project_version) | version and repository of a project |
| [copa_add_option](@ref copa_add_option) | an option listed in the summary |
| [copa_show_options](@ref copa_add_option) | summary of the options in the configure output |
| [copa_setup_install](@ref copa_setup_install) | interface target, install rules, and package configuration |
| [copa_setup_standalone](@ref copa_setup_standalone) | target that flattens a library into one header |
| [copa_setup_cpack](@ref copa_setup_cpack) | `.deb`, `.rpm`, and archive packages |
| [copa_setup_test_targets](@ref copa_setup_test_targets) | aggregate target of the tests |
| [copa_glob_unit](@ref copa_glob_unit) | one test per source that matches a glob |
| [copa_make_unit](@ref copa_make_unit) | one test per source of a list |
| [copa_make_single_unit](@ref copa_make_single_unit) | one test from several sources |
| [copa_glob_failure_unit](@ref copa_glob_failure_unit) | one test per source that must not compile, from a glob |
| [copa_make_failure_unit](@ref copa_glob_failure_unit) | one test from a source that must not compile |
| [copa_setup_sanitizers](@ref copa_setup_sanitizers) | flags of ASan, UBSan, TSan, and MSan |
| [copa_setup_coverage](@ref copa_setup_coverage) | coverage flags, with targets for a run and its report |
| [copa_setup_compile_cost](@ref copa_setup_compile_cost) | peak memory and CPU time of each compilation |
| [copa_setup_time_trace](@ref copa_setup_time_trace) | compile time by phase, template, and function |
| [copa_setup_heavy_pool](@ref copa_setup_heavy_pool) | limit on the heaviest units compiled at once |
| [copa_setup_doxygen](@ref copa_setup_doxygen) | target that builds a Doxygen site |
| [copa_setup_pch](@ref copa_setup_pch) | precompiled header shared by test units |
| [copa_setup_precommit_hooks](@ref copa_setup_precommit_hooks) | target that installs git hooks |

Any other `copa_*` function or macro found in `copacabana/cmake/` is internal, and may change without notice.

## Shared behavior {#cmake-functions-shared-behavior}

An unknown argument is an error, which names the function and the argument. If `PATTERN` is misspelled in a call to
`copa_glob_unit`, the configure stops on this message:

```
[mylib] - copa_glob_unit: unknown argument(s) PATERN;unit/*.cpp
```

`QUIET` removes the status messages of a call. It is an argument of these functions:

- `copa_project_version`, `copa_show_options`
- `copa_setup_standalone`, `copa_setup_cpack`
- `copa_glob_unit`, `copa_make_unit`, `copa_glob_failure_unit`, `copa_make_failure_unit`
- `copa_setup_doxygen`, `copa_setup_precommit_hooks`

The sanitizer, coverage, and compile cost functions print status messages, and have no `QUIET`.

`copa_show_options` declares an option `<PROJECT>_QUIET`. If it is `ON`, no summary is printed. Other calls can follow
the same option through a variable:

@snippet quiet/CMakeLists.txt quiet

## Order of calls {#cmake-functions-order-of-calls}

Some calls use a result of an earlier one:

- `copa_project_version` must come before `copa_setup_install`, `copa_setup_cpack`, and `copa_setup_doxygen`, unless
  `project(VERSION)` has set a version.
- `copa_add_option` must come before `copa_show_options`. An option declared afterward is not in the summary.
- `copa_setup_standalone` must come before `copa_setup_pch` if a precompiled header includes the standalone header.
- `copa_setup_pch` must come before a unit function that takes its target as `PCH`. Otherwise, the configure fails.
- `copa_setup_compile_cost` must come after the unit functions if units are excluded.

`copa_setup_sanitizers`, `copa_setup_coverage`, `copa_setup_time_trace`, and `copa_setup_heavy_pool` may be called
before or after the units they apply to.

## Example {#cmake-functions-example}

A header-only library `mylib` has its headers in `include/mylib/`, one source per test in `test/unit/`, and the
[fetch of COPACABANA](@ref index) in `cmake/dependencies.cmake`. Its root `CMakeLists.txt` is:

@snippet mylib/CMakeLists.txt root

`test/CMakeLists.txt` declares the tests:

@snippet mylib/test/CMakeLists.txt tests

The tests must be built by their own target before `ctest` is run:

```sh
cmake -S . -B build
cmake --build build --target mylib-test
ctest --test-dir build
cmake --install build --prefix install
```
