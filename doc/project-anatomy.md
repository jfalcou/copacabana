# Anatomy of a project {#project-anatomy}

The **COPACABANA** functions create a project's test targets, install tree, documentation, and packages.

The examples come from the project in `test/example`, which **COPACABANA** CI builds.

In a project named `mylib`, the same layout has these names:

- the aggregate `mylib-test` and the target `unit.exe` both build the unit `unit.version.exe`
- the headers go to `include/mylib/`, the license to `share/doc/mylib/`, and the package to `share/mylib/`

## Test targets {#project-anatomy-targets}

[`copa_glob_unit`](@ref copa_glob_unit) builds one executable per source, named after its path with the separators
replaced by dots, and adds a target for each directory on that path. The aggregate `example-test` builds the units
of every glob that has no `TARGET`:

```
example-test                       the units of the globs without a TARGET
├── unit.types.structure.exe
├── unit.values.clamp.exe
├── unit.values.value.exe
├── unit.values.version.exe
└── standalone.header.exe

unit.exe                           every unit under unit/
├── unit.types.exe                 every unit under unit/types/
│   └── unit.types.structure.exe
└── unit.values.exe                every unit under unit/values/
    ├── unit.values.clamp.exe
    ├── unit.values.value.exe
    └── unit.values.version.exe

standalone.exe                     every unit under standalone/
└── standalone.header.exe

samples.exe                        every unit under samples/
└── samples.demo.exe

example-samples                    a second glob, with a TARGET
└── samples.demo.exe

failure.clamp_needs_ordering.exe   sources that must not compile, one ctest entry each
failure.member_on_an_int.exe
```

To build the tests of one function, build its executable: `ninja unit.values.clamp.exe`.
[`copa_setup_test_targets`](@ref copa_setup_test_targets) creates the aggregate `<project>-test` (`example-test` here)
and stores its name in `PROJECT_TEST_TARGET`. The reusable workflows build
that target.

The units are excluded from the default build, except the samples, whose glob passes `IMPLICIT`. A `copa_glob_unit` call
with a `TARGET` puts its units under that target instead of `example-test`.
[`copa_glob_failure_unit`](@ref copa_glob_failure_unit) adds sources that must not compile, each with its expected
diagnostic written in the source. No aggregate includes them.

## Install tree {#project-anatomy-install}

[`copa_setup_install`](@ref copa_setup_install) installs this tree without any install rule in the
project:

```
include/libexample/                 the headers of INCLUDE
  example.hpp
  first.hpp
  second.hpp
share/doc/EXAMPLE/                  the files of DOC, typically the license
  LICENSE
share/example/                      the package that find_package reads
  example-config.cmake              generated, with @PACKAGE_INIT@ and its helpers
  example-config-version.cmake      generated, with SameMajorVersion by default
  example-targets.cmake             the exported INTERFACE target
```

An architecture-independent package goes to `share/<project>`. `ARCH_INDEPENDENT NO` moves the three `.cmake` files
to `lib/cmake/<project>`, beside the binaries they must match, and writes a version file that checks the pointer size.

The generated configuration file uses `@PACKAGE_INIT@` and the `set_and_check` helpers, so its paths stay valid after
the prefix is moved. A package that needs `find_dependency` passes another template to `copa_setup_install(CONFIG ...)`.

A consumer of `mylib` needs only the installed package:

@snippet consumer/CMakeLists.txt consumer

## Documentation

[`copa_setup_doxygen`](@ref copa_setup_doxygen) adds the target `<project>-doxygen`, which the
[documentation workflow](@ref documentation-workflow) builds. At configure time, it generates these files in
`copa-doxygen/` under the build directory, and Doxygen reads them as its header, stylesheet, and extra files:

- `color.css`, derived from the project's color
- `godbolt-config.js`, the Compiler Explorer settings
- `base.html`, the page header, filled with the project's values
- `compile-cost.html`, the [compile cost](@ref compile-cost) viewer

The project's `doc/Doxyfile` sets the project values and includes the [shared settings](@ref doxyfile). It is
usually about ten lines long.

## Packages

[`copa_setup_cpack`](@ref copa_setup_cpack) selects the CPack generators of each platform:

- `TGZ`, `DEB`, and `RPM` on Linux
- `TGZ` and `DragNDrop` on macOS
- `ZIP` on Windows

`cpack` then produces these packages from the install tree above.
[`copa_setup_standalone`](@ref copa_setup_standalone) flattens the library into a single header by inlining its
internal includes. That header is for users who copy the library into their tree instead of installing it.

## Dependencies and options {#project-anatomy-options}

`cmake/dependencies.cmake` runs before the project declares its options, because it fetches **COPACABANA**, which
defines `copa_add_option`. A package needed only under an option is declared there and fetched after the option
is declared.

The template defines the macro `mylib_get_package` to fetch such a package. It calls `CPMGetPackage`, or
`find_package` when the [dependencies come from the environment](@ref project-anatomy-dependencies). For a project that
needs `fmt` only for its tests, `cmake/dependencies.cmake` and `CMakeLists.txt` contain:

```cmake
## cmake/dependencies.cmake, where every version is written
CPMAddPackage(NAME COPACABANA GITHUB_REPOSITORY jfalcou/copacabana VERSION <version> GIT_TAG <sha>)
CPMDeclarePackage(fmt NAME fmt GITHUB_REPOSITORY fmtlib/fmt GIT_TAG 11.2.0 OPTIONS "FMT_TEST OFF" "FMT_DOC OFF")

## CMakeLists.txt, after copa_add_option
if(MYLIB_BUILD_TEST)
  mylib_get_package(fmt)
endif()
```

`CPMDeclarePackage` only records the arguments, so every version stays in `dependencies.cmake` and each fetch runs after
its option is declared. A `CPMAddPackage` guarded by an option inside `dependencies.cmake`
[does not fetch its package](@ref troubleshooting-dependency) on the first configure of a fresh clone.

## Dependencies from the environment {#project-anatomy-dependencies}

The template declares `<PROJECT>_EXTERNAL_DEPENDENCIES`, `OFF` by default, for builds where a package manager supplies
the dependencies, as a vcpkg port does. `cmake/dependencies.cmake` declares it with `option()`, because
`copa_add_option` does not exist yet there. `CMakeLists.txt` declares it again with `copa_add_option`, which lists it
in the option summary.

With the option `ON`:

- `cmake/dependencies.cmake` requires `COPACABANA_SOURCE_DIR` to point to the root of a **COPACABANA** checkout. It
  returns before it includes CPM.
- `copa_setup_doxygen` still fetches its stylesheet and highlight.js into `_deps` when the documentation is built.
- The macro `<project>_get_package` calls `find_package(<name> CONFIG REQUIRED)` instead of `CPMGetPackage`, for a
  package fetched after the options.

`<project>_get_package` is a macro so that the variables set by CPM and `find_package` stay visible to the caller. A
package that `dependencies.cmake` fetches unconditionally with `CPMAddPackage` needs a `find_package` call before the
`return()`.

The template writes these lines, with the project name replacing `<project>` and `<PROJECT>`:

```cmake
## cmake/dependencies.cmake, before CPM
option(<PROJECT>_EXTERNAL_DEPENDENCIES "Take dependencies from the environment instead of fetching them" OFF)

macro(<project>_get_package name)
  if(<PROJECT>_EXTERNAL_DEPENDENCIES)
    find_package(${name} CONFIG REQUIRED)
  else()
    CPMGetPackage(${name})
  endif()
endmacro()

if(<PROJECT>_EXTERNAL_DEPENDENCIES)
  if(NOT COPACABANA_SOURCE_DIR)
    message(FATAL_ERROR "[${PROJECT_NAME}] - dependencies from the environment need COPACABANA_SOURCE_DIR")
  endif()
  return()
endif()

## CMakeLists.txt, after copa_add_option
if(<PROJECT>_BUILD_TEST)
  <project>_get_package(fmt)
endif()
```

A package manager configures the project with a **COPACABANA** checkout and the install prefix of the other
packages:

```bash
cmake --preset clang -DMYLIB_EXTERNAL_DEPENDENCIES=ON \
      -DCOPACABANA_SOURCE_DIR=/path/to/copacabana -DCMAKE_PREFIX_PATH=/path/to/prefix
```

The `external-dependencies` job of the template's `integration.yml` runs the same configure without a preset, with
`clang++`:

- It clones **COPACABANA** at the pin of `cmake/dependencies.cmake`.
- It installs into `deps/prefix` each package that `cmake/dependencies.cmake` declares by `CPMDeclarePackage`.
- It configures with `deps/prefix` as the install prefix of the other packages, and checks that no `_deps` directory
  exists.
- It builds and runs the tests.

Without the option, a project can still use installed packages and fetch the rest. With `CPM_USE_LOCAL_PACKAGES` set
on the command line, or in the environment at the first configure of a build tree, every `CPMAddPackage` tries
`find_package` first.
