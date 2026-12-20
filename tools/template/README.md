<img src="doc/logo.svg" alt="SAMPLE logo" width="8%" align="left"/>

# SAMPLE - @brief@

[![License](https://img.shields.io/badge/license-BSL-green?style=plastic)](./LICENSE.md)
<!-- @if github@ -->
[![CI](@remote@/actions/workflows/ci.yml/badge.svg?event=schedule)](@remote@/actions/workflows/ci.yml?query=event%3Aschedule)
<!-- @endif@ -->

<br clear="left"/>

**SAMPLE** is a header-only C++20 library, built with the
[COPACABANA](https://jfalcou.github.io/copacabana/) CMake functions.

## Features

- **Header-only**: the header `<sample/sample.hpp>` contains the whole library, and the CMake target `sample::sample`
  sets its include path and its C++ standard.
- **Version**: `sample::version` is the library version, as `major.minor.patch`.

## Example

`sample::version` is a `std::string_view`, which can be written to an output stream:

```cpp
#include <sample/sample.hpp>

#include <iostream>

int main()
{
  std::cout << "sample ";
  std::cout << sample::version << "\n";
}
```

```text
sample 0.1.0
```

## Installation

With [CPM.cmake](https://github.com/cpm-cmake/CPM.cmake):

```cmake
CPMAddPackage(NAME sample GIT_REPOSITORY "@remote@.git" GIT_TAG main)
target_link_libraries(mine PRIVATE sample::sample)
```

With [FetchContent](https://cmake.org/cmake/help/latest/module/FetchContent.html):

```cmake
include(FetchContent)
FetchContent_Declare(sample GIT_REPOSITORY "@remote@.git" GIT_TAG main)
FetchContent_MakeAvailable(sample)
target_link_libraries(mine PRIVATE sample::sample)
```

From the source, installed under a prefix that `find_package` searches:

```bash
git clone @remote@.git sample
cmake -S sample -B sample/build -G Ninja -DSAMPLE_BUILD_TEST=OFF
cmake --install sample/build --prefix <prefix>
```

```cmake
find_package(sample CONFIG REQUIRED)
target_link_libraries(mine PRIVATE sample::sample)
```

<!-- @if standalone@ -->
As a single header, `sample.hpp`, which the target `sample-standalone` writes in the build directory:

```bash
cmake -S . -B build -G Ninja -DSAMPLE_BUILD_TEST=OFF
cmake --build build --target sample-standalone
```

<!-- @endif@ -->
## Supported Compilers

- C++ standard: C++20.
- Compilers:
  - GCC 15 and 16
  - Clang 22
  - Apple Clang, on macOS 15
  - MSVC and clang-cl, with Visual Studio 2022
- Dependencies: none

## Documentation

<!-- @if github@ -->
The **SAMPLE** [documentation](@site@) is a Doxygen site, published from `main`.
The target `sample-doxygen` writes it in `build/doc`:
<!-- @else@ -->
The **SAMPLE** documentation is a Doxygen site, which the target `sample-doxygen` writes in `build/doc`:
<!-- @endif@ -->

```bash
cmake -S . -B build -G Ninja -DSAMPLE_BUILD_DOCUMENTATION=ON
cmake --build build --target sample-doxygen
```

## Building and Testing

```bash
cmake -S . -B build -G Ninja
cmake --build build --target sample-test
ctest --test-dir build
```

`cmake --list-presets` lists the presets in `CMakePresets.json`, one per compiler and configuration.

| Option | Default | Effect |
|---|---|---|
| `SAMPLE_BUILD_TEST` | `ON` in the top-level project, `OFF` in a subproject | builds the tests |
| `SAMPLE_BUILD_DOCUMENTATION` | `OFF` | adds the target `sample-doxygen` |
| `SAMPLE_ENABLE_SANITIZERS` | `OFF` | builds the tests with ASan and UBSan |
| `SAMPLE_ENABLE_COVERAGE` | `OFF` | adds the target `sample-coverage-report` |
| `SAMPLE_COMPILE_COST` | `OFF` | measures the peak memory and the CPU time that each test takes to compile |
| `SAMPLE_EXTERNAL_DEPENDENCIES` | `OFF` | takes the dependencies from the environment, without fetching them |

## Contributing

Bug reports and feature requests are filed as [issues](@remote@/issues), and changes are submitted as pull
requests. The project's [pre-commit](https://pre-commit.com/) hooks format the code before each commit. Every
participant follows the [code of conduct](CODE_OF_CONDUCT.md).

## License

**SAMPLE** is distributed under the [Boost Software License, Version 1.0](LICENSE.md).
