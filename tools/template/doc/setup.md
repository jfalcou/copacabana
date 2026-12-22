Installation {#setup}
============

# Prerequisites

- C++ standard: C++20.
- Compilers tested in CI:
  - GCC 15 and 16
  - Clang 22
  - Apple Clang, on macOS 15
  - MSVC and clang-cl, with Visual Studio 2022
- CMake 3.24 or later.

When it is configured, the **SAMPLE** CMake project fetches the **COPACABANA** CMake functions it is built with.

# Installation

The CMake target to link is `sample::sample`, which sets the include path and the C++ standard.

## CPM {#setup-cpm}

With [CPM.cmake](https://github.com/cpm-cmake/CPM.cmake) included in the project:

```cmake
CPMAddPackage(NAME sample GIT_REPOSITORY "@remote@.git" GIT_TAG main)
add_executable(my_app main.cpp)
target_link_libraries(my_app PRIVATE sample::sample)
```

## FetchContent {#setup-fetchcontent}

FetchContent declares the library and makes its target available:

```cmake
include(FetchContent)
FetchContent_Declare(sample GIT_REPOSITORY "@remote@.git" GIT_TAG main)
FetchContent_MakeAvailable(sample)
add_executable(my_app main.cpp)
target_link_libraries(my_app PRIVATE sample::sample)
```

## Git clone {#setup-git-clone}

The library is header-only, so it installs without a build step, under a prefix the user chooses:

```bash
git clone @remote@.git sample
cmake -S sample -B sample/build -G Ninja -DSAMPLE_BUILD_TEST=OFF
cmake --install sample/build --prefix <prefix>
```

A project configured with `-DCMAKE_PREFIX_PATH=<prefix>` finds the library with:

```cmake
find_package(sample CONFIG REQUIRED)
add_executable(my_app main.cpp)
target_link_libraries(my_app PRIVATE sample::sample)
```

<!-- @if standalone@ -->
## Single header {#setup-standalone}

The target `sample-standalone` writes the whole library as one header, `sample.hpp`, in the build directory.
When a program includes it as `"sample.hpp"`, no other library file is needed:

```bash
cmake -S . -B build -G Ninja
cmake --build build --target sample-standalone
```

<!-- @endif@ -->
# First program {#setup-first}

The program prints the library version when it runs:

@godbolt{doc/version.cpp,snippet}
