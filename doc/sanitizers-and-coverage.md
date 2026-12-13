# Sanitizers and coverage {#sanitizers-and-coverage}

`copa_setup_sanitizers` and `copa_setup_coverage` add their flags to an `INTERFACE` target rather than to the
executables, so every target that links against it is instrumented. That target is the first argument of both,
given by position. It must be declared before the call.

## copa_setup_sanitizers {#copa_setup_sanitizers}

`copa_setup_sanitizers` adds the flags of the requested sanitizers to an interface target.

```cmake
copa_setup_sanitizers( <target> [ENABLE_ASAN] [ENABLE_UBSAN] [ENABLE_TSAN] [ENABLE_MSAN] )
```

**Parameters**

| Name | Default | Effect |
|---|---|---|
| `<target>` | required | interface target to which the flags are added |
| `ENABLE_ASAN` | off | `-fsanitize=address`, or `/fsanitize=address` under MSVC |
| `ENABLE_UBSAN` | off | `-fsanitize=undefined` |
| `ENABLE_TSAN` | off | `-fsanitize=thread` |
| `ENABLE_MSAN` | off | `-fsanitize=memory` |

**Sets**

- under GCC and Clang, the flags as `INTERFACE` compile and link options, so a unit that links against the target is
  compiled and linked with them
- under MSVC, `/fsanitize=address` and `/Z7` as `INTERFACE` compile options, and `/INCREMENTAL:NO` and `/DEBUG` as
  `INTERFACE` link options, so that the reports of ASan contain symbols and line numbers

**Notes**

- The flags are usage requirements of the target, so the call can be placed before or after the declaration of the
  units.
- Under GCC and Clang, ASan combined with TSan or with MSan is an error of the configure, rather than a binary that
  fails at its first allocation. TSan combined with MSan is an error of the compiler.
- MSan is supported by Clang alone. If it is requested under GCC, the configure prints a warning, and the units do not
  compile.
- UBSan reports an error without stopping the program, so a test can pass despite the report. If the environment
  variable `UBSAN_OPTIONS` is set to `halt_on_error=1`, such a test fails.
- Under GCC and Clang, a report gives line numbers only if the units have debug information, as in the `Debug` and
  `RelWithDebInfo` build types.
- MSVC supports ASan alone. A request for UBSan, TSan, or MSan prints a warning and adds no flag for them.
- Under a compiler other than GCC, Clang, or MSVC, no flag is added and no message is printed: the build stays
  valid, uninstrumented.

**Example**

ASan and UBSan are enabled by an option of the project, for every unit that links against `mylib_tests`:

@snippet sanitizers/CMakeLists.txt sanitizers

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Debug -DMYLIB_ENABLE_SANITIZERS=ON
cmake --build build --target mylib-test
UBSAN_OPTIONS=halt_on_error=1 ctest --test-dir build
```

## copa_setup_coverage {#copa_setup_coverage}

`copa_setup_coverage` instruments an interface target for coverage, and adds the targets that run the test suite and
report its coverage.

```cmake
copa_setup_coverage( <target> [PREFIX <name>] [FILTER <path>] [DEPENDS <target>] )
```

**Parameters**

| Name | Default | Effect |
|---|---|---|
| `<target>` | required | interface target to which the flags are added |
| `PREFIX` | the project name in lowercase | prefix of the generated targets, also used by the defaults of `FILTER` and `DEPENDS` |
| `FILTER` | `<source>/include/<prefix>/` | regular expression on the absolute paths of the files reported on, `<source>` being the source directory of the project |
| `DEPENDS` | `<prefix>-test` | the target that builds the tests |

**Creates**

- `<prefix>-coverage`, which builds `DEPENDS`, deletes the counters (`.gcda` files) of the build tree, then runs the
  suite through ctest
- `<prefix>-coverage-report`, which runs `<prefix>-coverage`, turns the counters into `coverage/index.html` and
  `coverage/summary.json` under the build tree, and prints the line, function, and branch rates

**Sets**

- `--coverage` and `-fprofile-update=atomic` as `INTERFACE` compile options, with `-fprofile-abs-path` as well under
  GCC
- `--coverage` as an `INTERFACE` link option

**Requires**

- gcovr, in version 7 for the figures of the CI: `pip install 'gcovr<8'`
- the target `DEPENDS`, which the unit functions create under its default name
- under GCC, a `gcov` of the major version of the compiler, `gcov-<major>` or `gcov`
- under Clang, an `llvm-cov` of the major version of the compiler, `llvm-cov-<major>` or `llvm-cov`, which gcovr
  runs as `llvm-cov gcov`

**Notes**

- gcovr, `gcov`, and `llvm-cov` are checked at configure time, and each error names the tool or the package to install.
  Without the check, a mismatch of versions fails with an unclear message: `gcov-14` cannot process the notes written by
  g++-15, and the error of gcovr is `could not infer a working directory`, which names neither the tool nor the version.
- gcovr 8 counts the lines of a template once per instantiation, while gcovr 7 counts them once. For a header-only
  template library, the totals of gcovr 8 can thus be larger than the files themselves, and the configure prints a
  warning.
- If a unit is deleted or renamed, its old notes (`.gcno` files) remain in the build tree, and gcovr stops on them. The
  report must then be built in an empty build tree.
- If a test fails, the build of the report fails, and no report is written.
- If no file matches `FILTER`, the report is empty, and no error is printed.
- Without `-fprofile-abs-path`, GCC stores the paths of the notes relative to the object file, gcov resolves none of
  the library headers, and the report of a header-only library is empty.
- `-fprofile-update=atomic` makes every increment of a counter atomic. Without it, the threads of a test race on
  the counters, the hit counts of gcov turn negative
  ([GCC bug 68080](https://gcc.gnu.org/bugzilla/show_bug.cgi?id=68080)), and gcovr stops at the first one.
- The report covers the library rather than the tests that exercise it, as `FILTER` selects. Unreachable branches
  and branches that only throw are excluded.
- gcovr searches the build tree of the project alone, since `--root` alone would also collect a sibling build made by
  another compiler, whose notes the local gcov cannot process.
- If the compiler is neither GCC nor Clang, the configure stops with an error.

**Example**

Coverage is enabled by an option of the project, and its report is built by one target:

@snippet coverage/CMakeLists.txt coverage

```sh
cmake -S . -B build -DMYLIB_ENABLE_COVERAGE=ON
cmake --build build --target mylib-coverage-report
```
