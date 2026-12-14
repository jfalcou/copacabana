# Packaging and install {#packaging-and-install}

Six functions of **COPACABANA** set a version and options for a project, then turn its source tree into an installed
and packaged library.

## copa_project_version {#copa_project_version}

`copa_project_version` sets the version of a project, with the URL of its repository.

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

- `PROJECT_VERSION` in the calling scope, with its parts under names that `project(VERSION)` uses:
  - `PROJECT_VERSION_MAJOR`
  - `PROJECT_VERSION_MINOR`
  - `PROJECT_VERSION_PATCH`
- `COPA_PROJECT_REPOSITORY`, from `REPOSITORY`

**Notes**

- `project()` and `find_package` accept digits only. Version `1.2.3a` must thus be set by this function, and requested
  as `1.2.3` by consumers.
- Pages built by [`copa_setup_doxygen`](@ref copa_setup_doxygen) link to `REPOSITORY` from a GitHub corner. If no
  repository is given, they have no corner.

**Example**

Version `1.2.3a` is set for a project hosted on GitHub. The configure prints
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
| `LABEL` | `<name>` without its prefix `<PROJECT>_`, in words | label in the summary: `MYLIB_COMPILE_COST` gives `Compile cost` |
| `QUIET` | off | no summary, as if `<PROJECT>_QUIET` were `ON` |

**Sets**

- an option, as `option()` does
- a list of options declared in the project, in order, each with its label
- `<PROJECT>_QUIET`, declared by `copa_show_options` with a default of `OFF`. If it is `ON`, no summary is printed. The
  summary does not list it.

**Creates**

- with `copa_show_options`, a summary that gives the build type if `CMAKE_BUILD_TYPE` is set, then one aligned line per
  option

**Notes**

- An existing call to `option()` can be converted by changing its name. All options are then listed, while a summary
  written by hand, with a `message()` per option, can miss the last option added.
- Lists are kept per project. If a build contains two projects, for example a library and its test framework, options
  of each project are printed under the corresponding name.
- `copacabana.cmake` must be included before an option is declared, and an option must be declared before it is read.
  `if(MYLIB_BUILD_TEST)` is false before that declaration, unless a preset or the command line sets this option.
- With `${PROJECT_IS_TOP_LEVEL}` as `<default>`, an option is `ON` in the main project of a build, and `OFF` in a
  project included by another. The tests of a library are then not built in a project that uses it.
- A variable derived from `<PROJECT>_QUIET` can pass `QUIET` to
  [other calls](@ref cmake-functions-shared-behavior).

**Example**

If two options of `mylib` are configured in `Debug`, their summary is as shown in these comments:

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
| `LIBRARY` | required | name of both target and package |
| `NAMESPACE` | `LIBRARY` | prefix of the alias |
| `FEATURES` | none | compile features of the interface target |
| `INCLUDE` | none | header directories, each installed under `CMAKE_INSTALL_INCLUDEDIR` |
| `DOC` | none | files installed into `CMAKE_INSTALL_DOCDIR`, for example the license |
| `LIB` | none | files installed into `${CMAKE_INSTALL_LIBDIR}/<name>` |
| `COMPATIBILITY` | `SameMajorVersion` | a mode of [write_basic_package_version_file](https://cmake.org/cmake/help/latest/module/CMakePackageConfigHelpers.html): by default, 4.1 satisfies a request for 4.0 |
| `ARCH_INDEPENDENT` | `YES` | package configuration in `share/<name>` rather than `lib/cmake/<name>` |
| `DESTINATION` | derived from `ARCH_INDEPENDENT` | directory of the package configuration |
| `CONFIG` | `copacabana/cmake/asset/package-config.cmake.in` | template of `<name>-config.cmake` |

**Creates**

- an `INTERFACE` target `<name>_lib`, with an alias `<ns>::<name>`. The alias is the name to link against, both in the
  project and in a consumer.
- under the install prefix:
  - directories of `INCLUDE`, with files of `DOC` and `LIB`
  - `<name>-config.cmake`, which sets `<NAME>_LIBRARIES` to the alias, `<NAME>` being the name in uppercase
  - `<name>-config-version.cmake`
  - `<name>-targets.cmake`

**Requires**

- a project version, set by [`copa_project_version`](@ref copa_project_version) or `project(VERSION)`. Without it, the
  configure fails on the message `No VERSION specified`.
- headers under `include/` of the project, which is the include directory of the target during a build. If that
  directory is missing, no error is reported during configure or install.

**Notes**

- `<name>-config.cmake` is generated with `@PACKAGE_INIT@` and its `set_and_check` helpers, so its paths remain valid if
  the prefix is moved. Packages with additional requirements, for example `find_dependency` calls, should provide
  another template as `CONFIG`, written from a copy of the default template.
- As the target is an `INTERFACE` library, a compiled library must add its own `install(TARGETS ...)`.
- If `ARCH_INDEPENDENT` is `NO`, the package is installed next to its binaries, with a version file that checks pointer
  width. `find_package` searches both directories, so the package is found in either case.
- `DOC` files of nested projects, for example dependencies added by CPM, are installed into `share/doc/<PROJECT_NAME>`,
  because `CMAKE_INSTALL_DOCDIR` is then inherited from the outer project.

**Example**

Headers of a library `mylib` are installed with its license:

@snippet packaging/CMakeLists.txt install

A consumer can find the package in an install prefix through `CMAKE_PREFIX_PATH`:

@snippet consumer/CMakeLists.txt consumer

```sh
cmake --install build --prefix /opt/mylib
cmake -S consumer -B consumer/build -DCMAKE_PREFIX_PATH=/opt/mylib
```

## copa_setup_standalone {#copa_setup_standalone}

`copa_setup_standalone` adds a target that flattens a library into a single header. Each `#include` of a library header
is replaced by the content of that header.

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
| `QUIET` | off | no status message, with a quiet search for Python |

**Creates**

- a target that writes `<FILE>` into `OUTPUT` or `<DESTINATION>/<ROOT>`, and writes it again if one of the headers in it
  changes. The header is removed by `clean`.

**Sets**

- `PROJECT_STANDALONE_TARGET`, set to the target name in the calling scope

**Requires**

- a Python interpreter, which runs `embed.py`. Without Python, the target is not created, and a status message is
  printed unless `QUIET` is given.
- `OUTPUT` or `DESTINATION`. If both are missing, the configure fails.

**Notes**

- If both are given, `OUTPUT` is used. `OUTPUT "${PROJECT_BINARY_DIR}"` keeps a generated header out of the source tree,
  while `DESTINATION standalone` writes it into `standalone/<ROOT>` of that tree.
- The [standalone workflow](https://github.com/jfalcou/copacabana/wiki/Standalone-Workflow) builds the target under its
  default name.
- An `#include` is replaced only if it names a header under `ROOT`. Headers of a dependency stay as `#include`
  directives.
- An inlined header appears once. Its `#pragma once` is removed, as is an include guard if its macro ends in
  `_INCLUDED`. The guard of `FILE` is kept.
- Comments above the first preprocessor line of `FILE`, including the license, are kept. All other comments are removed.
  String and character literals are copied unchanged, including raw strings.

**Example**

A target `mylib-standalone` flattens `include/mylib/mylib.hpp` into `mylib.hpp` of the build directory:

@snippet packaging/CMakeLists.txt standalone

## copa_setup_cpack {#copa_setup_cpack}

`copa_setup_cpack` configures CPack, so that `cpack` can build packages from an install tree.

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
| `DEB_DEPENDENCIES` | none | dependencies of a `.deb`, in dpkg syntax |
| `RPM_DEPENDENCIES` | none | dependencies of an `.rpm`, in rpm syntax |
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
  configure prints no error, and `cpack` fails.

**Notes**

- `cpack` must be run in a build directory, where it builds a package for each entry of `CPACK_GENERATOR`. An `.rpm`
  cannot be built without `rpmbuild`.
- A package contains the files that [`copa_setup_install`](@ref copa_setup_install) installs. A file left out of the
  install is missing from every package.
- Dependencies are passed to dpkg or rpm as written: `libc6 (>= 2.28)` for dpkg, `glibc >= 2.28` for rpm.
- CPack is included by this function after its variables are set, so projects should not include CPack again. Other
  `CPACK_` variables, for example `CPACK_PACKAGE_HOMEPAGE_URL`, can be set before the call.
- If `CPACK_GENERATOR` is set before the call, its value is replaced. Other generators can be selected by `cpack -G`.
- A `.deb` has the architecture of the machine that builds it, even for a header-only library, unless
  `CPACK_DEBIAN_PACKAGE_ARCHITECTURE` is set to `all` before the call.

**Example**

Packages of `mylib` have a vendor, a license, and a dependency on the C library:

@snippet packaging/CMakeLists.txt cpack
