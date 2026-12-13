# Test targets {#test-targets}

The test functions of **COPACABANA** build test sources into executables and register these with ctest. Each
executable is gathered under an aggregate target. The functions are called from the `CMakeLists.txt` of the test
directory, which the root `CMakeLists.txt` adds after a call to `enable_testing()`.

In the examples, `mylib_tests` is an interface target of the project, which links to the library and to its test
framework. It must be declared in the root `CMakeLists.txt`:

@snippet tests/CMakeLists.txt declare

`ctest` does not build the units, so the aggregate must be built first:

```sh
cmake --build build --target mylib-test
ctest --test-dir build
```

## copa_setup_test_targets {#copa_setup_test_targets}

`copa_setup_test_targets` creates the test aggregate of the project if it does not exist yet. Its name is set in the
calling scope.

```cmake
copa_setup_test_targets()
```

**Creates**

- the custom target `<project>-test` (the project name in lowercase), which builds every unit gathered under it

**Sets**

- `PROJECT_TEST_TARGET`, set to the aggregate name in the calling scope, whether or not this call created the target

**Notes**

- The unit functions create the same aggregate if it does not exist, so the call can come before or after them. It can
  be left out if `PROJECT_TEST_TARGET` is not used.

**Example**

The samples of a library, gathered under a target `mylib-samples`, are built with its tests:

@snippet tests/test/CMakeLists.txt samples

## copa_glob_unit {#copa_glob_unit}

`copa_glob_unit` builds an executable for each source that matches a glob, and registers each executable with ctest.

```cmake
copa_glob_unit( [PATTERN <glob>] [RELATIVE <dir>] [INTERFACE <target>] [TARGET <name>]
                [EXTENSION <suffix>] [DESTINATION <subdir>] [PCH <target>]
                [DEPENDENCIES <target>...] [EXTERNALS <lib>...] [PROPERTIES <prop> <value>...]
                [IMPLICIT] [QUIET]
              )
```

**Parameters**

| Name | Default | Effect |
|---|---|---|
| `PATTERN` | `*.cpp` | glob, matched recursively, relative to `RELATIVE` if the pattern is not an absolute path |
| `RELATIVE` | the current source directory | base of the glob, of the source paths, and of the target names |
| `INTERFACE` | none | target every unit links against, such as the one of the test framework |
| `TARGET` | `<project>-test` | aggregate the units are gathered under |
| `EXTENSION` | `exe` | suffix of the target names, in place of the source extension |
| `DESTINATION` | `unit` | directory of the executables, under the binary directory of the project |
| `PCH` | none | target whose precompiled header every unit reuses |
| `DEPENDENCIES` | none | targets built before each unit |
| `EXTERNALS` | none | further libraries every unit links against |
| `PROPERTIES` | none | properties and their values, set on every unit by `set_target_properties` |
| `IMPLICIT` | off | units built by the default build |
| `QUIET` | off | no status message |

**Creates**

- an executable for each matching source. Its name is the path relative to `RELATIVE`, with dots for slashes and
  `EXTENSION` in place of the source extension (`unit/tuple/apply.cpp` becomes `unit.tuple.apply.exe`).
- the custom targets `unit.tuple.exe` and `unit.exe`, which build every unit under their path
- a ctest entry for each executable if the aggregate is the project test target. The entry runs in the directory of
  the executable.

**Notes**

- A unit is a plain executable, whatever its test framework is. `INTERFACE` can name the target of that framework.
- Another `TARGET` is how benchmarks and samples stay out of the test run. A unit gathered under another aggregate
  has no ctest entry, since the test target never builds it.
- The units are excluded from the default build, so a build without a target compiles no test. They are built by
  the aggregate, by the custom target of a directory, or by their own target.
- The glob is evaluated again at each build, so a source added under the pattern or removed from it reruns the
  configure. If no source matches, no unit is created, and no error is printed.
- If the toolchain sets `CMAKE_CROSSCOMPILING_CMD`, the ctest entry runs the executable through that command (the
  QEMU toolchains of the template set it to `qemu-aarch64`). A command with arguments is a CMake list,
  `qemu-aarch64;-L;/usr/aarch64-linux-gnu`, passed to ctest word by word.

**Example**

The sources of `unit/` are tests, while those of `benchmarks/` are built by a target `mylib-bench` and have no ctest
entry. They link against an interface target of their own, `mylib_bench`:

@snippet tests/test/CMakeLists.txt glob

## copa_make_unit {#copa_make_unit}

`copa_make_unit` builds an executable for each source of an explicit list, and registers each executable with ctest,
as `copa_glob_unit` does for the sources of a glob.

```cmake
copa_make_unit( FILES <file>... [INTERFACE <target>] [TARGET <name>] [EXTENSION <suffix>]
                [ROOT <dir>] [DESTINATION <subdir>] [PCH <target>] [IMPLICIT <0|1>]
                [DEPENDENCIES <target>...] [EXTERNALS <lib>...] [PROPERTIES <prop> <value>...]
                [QUIET]
              )
```

**Parameters**

| Name | Default | Effect |
|---|---|---|
| `FILES` | none | sources, each built into an executable |
| `INTERFACE` | none | target every unit links against |
| `TARGET` | `<project>-test` | aggregate the units are gathered under |
| `EXTENSION` | `exe` | suffix of the target names, in place of the source extension |
| `ROOT` | none | directory the `FILES` are read from if absolute, a label of the status message if relative |
| `DESTINATION` | `unit` | directory of the executables, under the binary directory of the project |
| `PCH` | none | target whose precompiled header every unit reuses |
| `IMPLICIT` | `0` | `1` for units built by the default build |
| `DEPENDENCIES` | none | targets built before each unit |
| `EXTERNALS` | none | further libraries every unit links against |
| `PROPERTIES` | none | properties and their values, set on every unit by `set_target_properties` |
| `QUIET` | off | no status message |

**Creates**

- an executable for each entry of `FILES`, named after the entry, with dots for slashes and `EXTENSION` in place of
  the source extension
- a custom target for every directory on the path of each entry, as `copa_glob_unit` does
- a ctest entry for each executable if the aggregate is the project test target

**Notes**

- Without an absolute `ROOT`, the `FILES` are relative to the current source directory. The target names are derived
  from the entries as written, whatever the `ROOT` is.
- `copa_glob_unit` is built on `copa_make_unit`: the sources of its glob, relative to `RELATIVE`, are its `FILES`, and
  `RELATIVE` is its `ROOT`.
- `IMPLICIT` is a value, `0` or `1`, and not a flag: `copa_glob_unit` sets it from its own flag.
- No target is created for a source whose target name already exists.

**Example**

Two sources are built into `algorithm.sort.exe` and `tuple.apply.exe`:

@snippet tests/test/CMakeLists.txt list

## copa_make_single_unit {#copa_make_single_unit}

`copa_make_single_unit` builds several sources into a single executable, for a suite that links as a whole.

```cmake
copa_make_single_unit( NAME <name> FILES <file>... [INTERFACE <target>] [TARGET <name>]
                       [EXTENSION <suffix>] [ROOT <dir>] [DESTINATION <subdir>] [PCH <target>]
                       [DEPENDENCIES <target>...] [EXTERNALS <lib>...] [PROPERTIES <prop> <value>...]
                     )
```

**Parameters**

| Name | Default | Effect |
|---|---|---|
| `NAME` | required | path of a source, from which the target name is derived as for `copa_make_unit` |
| `FILES` | required | sources, linked into the executable |
| `INTERFACE` | none | target the executable links against |
| `TARGET` | `<project>-test` | aggregate the executable is gathered under |
| `EXTENSION` | `exe` | suffix of the target name, in place of the extension of `NAME` |
| `ROOT` | none | directory the `FILES` are read from if absolute, the current source directory otherwise |
| `DESTINATION` | `unit` | directory of the executable, under the binary directory of the project |
| `PCH` | none | target whose precompiled header the executable reuses |
| `DEPENDENCIES` | none | targets built before the executable |
| `EXTERNALS` | none | further libraries the executable links against |
| `PROPERTIES` | none | properties and their values, set on the executable by `set_target_properties` |

**Creates**

- an executable named after `NAME`, with dots for slashes and `EXTENSION` in place of its extension
  (`single/joined.cpp` becomes `single.joined.exe`), gathered under the aggregate with the custom targets of its path
- its ctest entry if the aggregate is the project test target

**Notes**

- The executable is excluded from the default build. `IMPLICIT` and `QUIET` are not parameters of
  `copa_make_single_unit`, which prints no status message.
- `EXTENSION` replaces the last dotted part of the name, so a `NAME` without an extension loses its last component:
  `suite/joined` becomes `suite.exe`.

**Example**

Two sources are linked into one test, `single.joined.exe`:

@snippet tests/test/CMakeLists.txt single

## copa_glob_failure_unit and copa_make_failure_unit {#copa_glob_failure_unit}

`copa_glob_failure_unit` and `copa_make_failure_unit` declare sources that must fail to compile. Each source lists,
in comments, the diagnostics expected from the compiler.

```cmake
copa_glob_failure_unit( [PATTERN <glob>] [RELATIVE <dir>] [INTERFACE <target>] [QUIET] )
copa_make_failure_unit( FILE <file> [ROOT <dir>] [NAME <target>] [INTERFACE <target>] [QUIET] )
```

**Parameters**

| Name | Default | Effect |
|---|---|---|
| `PATTERN` | `failure/*.cpp` | glob, matched recursively, relative to `RELATIVE` if the pattern is not an absolute path |
| `RELATIVE` | the current source directory | base of the glob and of the target names |
| `FILE` | required | the source, relative to `ROOT` |
| `ROOT` | the current source directory | directory `FILE` is read from |
| `NAME` | derived from `FILE` | target name, `failure/narrowing.cpp` giving `failure.narrowing.exe` |
| `INTERFACE` | none | target the source links against |
| `QUIET` | off | no status message |

**Creates**

- a target for each source, excluded from every aggregate and from the default build (the build of the target is
  the test)
- a ctest entry for each target. The entry builds the target in the top-level build tree, and compares the compiler
  output with the diagnostics declared in the source.

**Notes**

- A failure unit is a test of the code of an interface that must not compile (a `static_assert`, or a constraint on
  a type), which no compiling unit exercises.
- The test passes if the source fails to compile and the compiler output contains every declared text. Each
  diagnostic is declared by a line `// build error: <text>`.
- A failure for another reason fails the test, since a typo, a missing header, or a renamed include also stops the
  build. The expected text is in the source rather than in the `CMakeLists.txt`, so the two change in the same edit.
- The message of a `static_assert` is the same under every compiler. A diagnostic worded by the compiler is not, so
  its line names the compiler: `gcc`, `clang`, or the lowercase identifier of another compiler (`msvc`).
- The lines that name another compiler are skipped. The test of a source without a line for the compiler in use is
  reported as skipped, and the test of a source that declares no diagnostic fails.
- The failure tests share the resource lock `copa-build-tree`, so ctest runs them one at a time: two builds of the
  same tree at once clash.

**Example**

Each source of `failure/` is a test, as is `rejected.cpp`:

@snippet tests/test/CMakeLists.txt failure

The message of a `static_assert` is declared once for every compiler:

@snippet tests/test/failure/box.cpp box

A diagnostic worded by the compiler is declared once per compiler:

@snippet tests/test/rejected.cpp rejected
