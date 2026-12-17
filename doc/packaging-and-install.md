# Packaging and install {#packaging-and-install}

Six **COPACABANA** functions set a project's version and options, install the project, and package it.

## copa_project_version {#copa_project_version}

`copa_project_version` sets the project version and, optionally, its repository URL.

```cmake
copa_project_version([MAJOR <n>] [MINOR <n>] [PATCH <n>] [REPOSITORY <url>] [QUIET])
```

**Parameters**

| Name | Default | Effect |
|---|---|---|
| `MAJOR` | `0` | major number |
| `MINOR` | `1` | minor number |
| `PATCH` | `0` | patch level, which may contain letters: `3a` is valid |
| `REPOSITORY` | none | URL of the project repository |
| `QUIET` | off | no status message |

**Sets**

- `PROJECT_VERSION` in the calling scope, with its parts in `PROJECT_VERSION_MAJOR`, `PROJECT_VERSION_MINOR`, and
  `PROJECT_VERSION_PATCH`, the names that `project(VERSION)` uses
- `COPA_PROJECT_REPOSITORY`, from `REPOSITORY`

**Notes**

- `project()` and `find_package` accept only digits. Set a version such as `1.2.3a` with this function.
  Consumers request it as `1.2.3`.
- Pages built by [`copa_setup_doxygen`](@ref copa_setup_doxygen) link to `REPOSITORY` from a GitHub corner. If no
  repository is given, they have no corner.

**Example**

A project hosted on GitHub sets version `1.2.3a`, and its configure step prints
`[mylib] - Setup for version 1.2.3a`:

@snippet packaging/CMakeLists.txt version

## copa_add_option and copa_show_options {#copa_add_option}

`copa_add_option` declares an option and records a label for it. `copa_show_options` prints a summary of all options
declared this way.

```cmake
copa_add_option(<name> <help> <default> [LABEL <text>])
copa_show_options([QUIET])
```

**Parameters**

| Name | Default | Effect |
|---|---|---|
| `<name>`, `<help>`, `<default>` | required | arguments passed to `option()` |
| `LABEL` | `<name>` without the `<PROJECT>_` prefix, as separate words | label in the summary: `MYLIB_COMPILE_COST` becomes `Compile cost` |
| `QUIET` | off | no summary, as if `<PROJECT>_QUIET` were `ON` |

**Sets**

- an option, as `option()` does
- a list of options declared in the project, in order, each with its label
- `<PROJECT>_QUIET`, declared by `copa_show_options` with a default of `OFF`. With `ON`, no summary is printed. The
  summary leaves this option out.

**Creates**

- a summary printed by `copa_show_options`, with the build type if `CMAKE_BUILD_TYPE` is set, then one aligned line per
  option

**Notes**

- To convert an `option()` call, rename the command. Unlike a `message()` per option written by hand, the summary
  cannot miss the last option added.
- Lists are kept per project. If a build contains two projects, for example a library and its test framework, each
  project's options are printed under its name.
- Include `copacabana.cmake` before declaring the options. `if(MYLIB_BUILD_TEST)` is false before the option is
  declared, unless a preset or the command line sets it.
- When a library's test option has `${PROJECT_IS_TOP_LEVEL}` as `<default>`, its tests are not built in a project that
  uses the library.
- A variable derived from `<PROJECT>_QUIET` can pass `QUIET` to
  [other calls](@ref cmake-functions-shared-behavior).

**Example**

A `Debug` configuration of `mylib` with two options prints the summary given in the comments:

@snippet packaging/CMakeLists.txt options

## copa_setup_install {#copa_setup_install}

`copa_setup_install` declares an interface target for a library, with install rules for its headers and for a package
configuration that `find_package` loads.

```cmake
copa_setup_install(LIBRARY <name>
                   [NAMESPACE <ns>] [FEATURES <feature>...] [INCLUDE <dir>...] [DOC <file>...]
                   [LIB <file>...] [COMPATIBILITY <mode>] [ARCH_INDEPENDENT <YES|NO>]
                   [DESTINATION <dir>] [CONFIG <template>])
```

**Parameters**

| Name | Default | Effect |
|---|---|---|
| `LIBRARY` | required | name of the target and the package |
| `NAMESPACE` | `LIBRARY` | prefix of the alias |
| `FEATURES` | none | compile features of the interface target |
| `INCLUDE` | none | header directories, each installed under `CMAKE_INSTALL_INCLUDEDIR` |
| `DOC` | none | files installed into `CMAKE_INSTALL_DOCDIR`, for example the license |
| `LIB` | none | files installed into `${CMAKE_INSTALL_LIBDIR}/<name>` |
| `COMPATIBILITY` | `SameMajorVersion` | mode of [write_basic_package_version_file](https://cmake.org/cmake/help/latest/module/CMakePackageConfigHelpers.html): by default, 4.1 satisfies a request for 4.0 |
| `ARCH_INDEPENDENT` | `YES` | package configuration in `share/<name>` rather than `lib/cmake/<name>` |
| `DESTINATION` | derived from `ARCH_INDEPENDENT` | package configuration directory |
| `CONFIG` | `copacabana/cmake/asset/package-config.cmake.in` | template for `<name>-config.cmake` |

**Creates**

- an `INTERFACE` target `<name>_lib`, with an alias `<ns>::<name>`. The alias is the name to link against, both in the
  project and in a consumer.
- under the install prefix:
  - the `INCLUDE` directories, with the `DOC` and `LIB` files
  - `<name>-config.cmake`, which sets `<NAME>_LIBRARIES` (the name in uppercase) to the alias
  - `<name>-config-version.cmake`
  - `<name>-targets.cmake`

**Requires**

- a project version, set by [`copa_project_version`](@ref copa_project_version) or `project(VERSION)`. Without it, the
  configure step fails with the message `No VERSION specified`.
- headers under the project's `include/` directory, which the target uses as its include directory during a build. If
  that directory is missing, neither the configure step nor the install reports an error.

**Notes**

- `<name>-config.cmake` is generated with `@PACKAGE_INIT@` and its `set_and_check` helpers, so its paths remain valid if
  the prefix is moved. A package that needs `find_dependency` calls passes another template
  as `CONFIG`, started from a copy of the default one.
- The target is an `INTERFACE` library, so a compiled library must add an `install(TARGETS ...)` call.
- If `ARCH_INDEPENDENT` is `NO`, the package is installed next to its binaries, with a version file that checks pointer
  width. `find_package` searches both directories.
- `DOC` files of nested projects, for example dependencies added by CPM, are installed into `share/doc/<PROJECT_NAME>`,
  because `CMAKE_INSTALL_DOCDIR` is then inherited from the outer project.

**Example**

A library `mylib` installs its headers with its license:

@snippet packaging/CMakeLists.txt install

A consumer can find the package in an install prefix through `CMAKE_PREFIX_PATH`:

@snippet consumer/CMakeLists.txt consumer

```sh
cmake --install build --prefix /opt/mylib
cmake -S consumer -B consumer/build -DCMAKE_PREFIX_PATH=/opt/mylib
```

## copa_setup_standalone {#copa_setup_standalone}

`copa_setup_standalone` adds a target that flattens a library into a single header. Each `#include` of a library header
is replaced by that header's content.

```cmake
copa_setup_standalone(FILE <header> SOURCE <dir> ROOT <subdir>
                      [TARGET <name>] [OUTPUT <abs-dir> | DESTINATION <rel-dir>] [QUIET])
```

**Parameters**

| Name | Default | Effect |
|---|---|---|
| `FILE` | required | root header, relative to `<SOURCE>/<ROOT>` |
| `SOURCE` | required | include directory, relative to the current source directory |
| `ROOT` | required | subdirectory of `SOURCE` that contains the library |
| `TARGET` | `<project>-standalone` | target name, from the project name in lowercase |
| `OUTPUT` | none | output directory, absolute |
| `DESTINATION` | none | output directory, relative to the current source directory, to which `ROOT` is appended |
| `QUIET` | off | no status message, and a quiet search for Python |

**Creates**

- a target that writes `<FILE>` into `OUTPUT` or `<DESTINATION>/<ROOT>`, and writes the file again when one of the
  inlined headers changes. `clean` removes the header.

**Sets**

- `PROJECT_STANDALONE_TARGET`, set to the target name in the calling scope

**Requires**

- a Python interpreter, which runs `embed.py`. Without Python, the target is not created, and a status message is
  printed unless `QUIET` is given.
- `OUTPUT` or `DESTINATION`. If both are missing, the configure step fails.

**Notes**

- If both are given, `OUTPUT` is used. `OUTPUT "${PROJECT_BINARY_DIR}"` keeps a generated header out of the source tree,
  while `DESTINATION standalone` writes it into `standalone/<ROOT>` in that tree.
- The [standalone workflow](@ref standalone-workflow) builds the target by its
  default name, `<project>-standalone`.
- An `#include` is replaced only if it refers to a header under `ROOT`. Headers of a dependency stay as `#include`
  directives.
- An inlined header appears once. Its `#pragma once` is removed, as is an include guard if its macro ends in
  `_INCLUDED`. `FILE` keeps its guard.
- Comments above the first preprocessor line in `FILE`, including the license, are kept. All other comments are removed.
  String and character literals are copied unchanged, including raw strings.

**Example**

A target `mylib-standalone` flattens `include/mylib/mylib.hpp` into `mylib.hpp` in the build directory:

@snippet packaging/CMakeLists.txt standalone

## copa_setup_cpack {#copa_setup_cpack}

`copa_setup_cpack` configures CPack to build packages from the install tree.

```cmake
copa_setup_cpack([VENDOR <name>] [DESCRIPTION <text>] [MAINTAINER <who>] [LICENSE_FILE <file>]
                 [DEB_DEPENDENCIES <dep>...] [RPM_DEPENDENCIES <dep>...] [QUIET])
```

**Parameters**

| Name | Default | Effect |
|---|---|---|
| `VENDOR` | `Copacabana User` | package vendor |
| `DESCRIPTION` | `A C++ library packaged with Copacabana.` | package summary |
| `MAINTAINER` | `VENDOR` | package contact |
| `LICENSE_FILE` | none | license file |
| `DEB_DEPENDENCIES` | none | `.deb` dependencies, in dpkg syntax |
| `RPM_DEPENDENCIES` | none | `.rpm` dependencies, in rpm syntax |
| `QUIET` | off | no status message |

**Sets**

| Variable | Value |
|---|---|
| `CPACK_PACKAGE_NAME` | `PROJECT_NAME` |
| `CPACK_PACKAGE_VERSION_MAJOR`, `_MINOR`, `_PATCH` | `PROJECT_VERSION_MAJOR`, `_MINOR`, `_PATCH` |
| `CPACK_PACKAGE_VENDOR` | `VENDOR` |
| `CPACK_PACKAGE_DESCRIPTION_SUMMARY` | `DESCRIPTION` |
| `CPACK_PACKAGE_CONTACT` | `MAINTAINER`, also `CPACK_DEBIAN_PACKAGE_MAINTAINER` on Linux |
| `CPACK_RESOURCE_FILE_LICENSE` | `LICENSE_FILE` |
| `CPACK_DEBIAN_PACKAGE_DEPENDS` | `DEB_DEPENDENCIES`, joined by commas |
| `CPACK_RPM_PACKAGE_REQUIRES` | `RPM_DEPENDENCIES`, joined by commas |
| `CPACK_GENERATOR` | `TGZ;DEB;RPM` on Linux, `TGZ;DragNDrop` on macOS, `ZIP` on Windows |

**Requires**

- a project version, set by [`copa_project_version`](@ref copa_project_version) or `project(VERSION)`. Without it, the
  configure step reports no error, and `cpack` fails.

**Notes**

- Run `cpack` in the build directory. It builds one package per entry of `CPACK_GENERATOR`, and an `.rpm` needs
  `rpmbuild`.
- A package contains exactly the files that [`copa_setup_install`](@ref copa_setup_install) installs.
- Dependencies are passed to dpkg or rpm as written: `libc6 (>= 2.28)` for dpkg, `glibc >= 2.28` for rpm.
- This function includes CPack after setting its variables, so a project should not include CPack again. Other
  `CPACK_` variables, for example `CPACK_PACKAGE_HOMEPAGE_URL`, can be set before the call.
- The call replaces an earlier value of `CPACK_GENERATOR`. Select other generators with `cpack -G`.
- A `.deb` has the architecture of the machine that builds it, even for a header-only library, unless
  `CPACK_DEBIAN_PACKAGE_ARCHITECTURE` is set to `all` before the call.

**Example**

The `mylib` packages have a vendor, a license, and a dependency on the C library:

@snippet packaging/CMakeLists.txt cpack
