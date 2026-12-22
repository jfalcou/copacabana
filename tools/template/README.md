<img src="doc/logo.svg" alt="SAMPLE logo" width="8%" align="left"/>

# SAMPLE - @brief@

<!-- @if github@ -->
[![Integration](@remote@/actions/workflows/integration.yml/badge.svg)](@remote@/actions/workflows/integration.yml)
[![Coverage](https://img.shields.io/endpoint?url=@site@/coverage/badge.json&style=plastic&cacheSeconds=1800)](@site@/coverage/)
[![CI](@remote@/actions/workflows/ci.yml/badge.svg?event=schedule)](@remote@/actions/workflows/ci.yml?query=event%3Aschedule)

[![Release](https://img.shields.io/github/v/release/@repository@?style=plastic&label=release)](@remote@/releases/latest)
<!-- @endif@ -->
[![License](https://img.shields.io/badge/license-BSL-green?style=plastic)](./LICENSE.md)
<!-- @if doi@ -->
[![DOI](https://img.shields.io/badge/DOI-@doi_badge@-blue?style=plastic)](https://doi.org/@doi@)
<!-- @endif@ -->
[![Discord](https://img.shields.io/discord/692734675726237696?style=plastic)](https://discord.gg/8A4Q4HkhcW)

<br clear="left"/>

**SAMPLE** is a header-only C++20 library, built with the
[COPACABANA](https://jfalcou.github.io/copacabana/) CMake functions.

## Features

- **Header-only**: the header `<sample/sample.hpp>` contains the whole library, and the CMake target `sample::sample`
  sets its include path and its C++ standard.
- **Version**: `sample::version` gives the major and minor version numbers, and `sample::codename` the release name.

## Example

`sample::version` has the members `major` and `minor`:

```cpp
#include <sample/sample.hpp>

#include <iostream>

int main()
{
  std::cout << "sample " << sample::version.major << '.' << sample::version.minor << "\n";
}
```

Run this program on [Compiler Explorer](https://godbolt.org/).

## Installation

With [CPM.cmake](https://github.com/cpm-cmake/CPM.cmake):

```cmake
CPMAddPackage(NAME sample GIT_REPOSITORY "@remote@.git" GIT_TAG main)
add_executable(my_app main.cpp)
target_link_libraries(my_app PRIVATE sample::sample)
```

<!-- @if github@ -->
**SAMPLE** can also be fetched by [FetchContent](@site@/setup.html#setup-fetchcontent) or [cloned with Git](@site@/setup.html#setup-git-clone).
<!-- @else@ -->
**SAMPLE** can also be fetched by [FetchContent](doc/setup.md) or [cloned with Git](doc/setup.md).
<!-- @endif@ -->

## Supported Compilers

**SAMPLE** compiles as C++20 with one of these compilers:

| Compiler | Minimum version |
|---|---|
| GCC | 15 |
| Clang | 22 |
| Apple Clang | macOS 15 default |
| MSVC | Visual Studio 2022 |
| clang-cl | Visual Studio 2022 |

## Documentation

<!-- @if github@ -->
The **SAMPLE** documentation is online at [@site@](@site@).
<!-- @else@ -->
The **SAMPLE** documentation is a Doxygen site, which the target `sample-doxygen` writes in `build/doc`:

```bash
cmake -S . -B build -G Ninja -DSAMPLE_BUILD_DOCUMENTATION=ON
cmake --build build --target sample-doxygen
```
<!-- @endif@ -->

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
| `SAMPLE_EXTERNAL_DEPENDENCIES` | `OFF` | takes the installed dependencies, and **COPACABANA** from `COPACABANA_SOURCE_DIR`, without fetching them |
<!-- @if benchmarks@ -->
| `SAMPLE_BUILD_BENCHMARKS` | `OFF` | adds the targets `sample-bench` and `sample-compile-bench` |
<!-- @endif@ -->

## Contributing

Bug reports and feature requests are filed as [issues](@remote@/issues), and changes are submitted as pull
requests.
<!-- @if github@ -->
A pull request follows the [contribution guide](CONTRIBUTING.md).
<!-- @endif@ -->

The project's [pre-commit](https://pre-commit.com/) hooks format the code before each commit, once
`cmake --build build --target sample-setup-hooks` installs them.

Every participant follows the [code of conduct](CODE_OF_CONDUCT.md).

## License

**SAMPLE** is distributed under the [Boost Software License, Version 1.0](https://opensource.org/licenses/BSL-1.0):

```text
Boost Software License - Version 1.0 - August 17th, 2003

Copyright : SAMPLE Project Contributors

Permission is hereby granted, free of charge, to any person or organization obtaining a copy of the
software and accompanying documentation covered by this license (the "Software") to use, reproduce,
display, distribute, execute, and transmit the Software, and to prepare derivative works of the
Software, and to permit third-parties to whom the Software is furnished to do so, all subject to the
following:

The copyright notices in the Software and this entire statement, including the above license grant,
this restriction and the following disclaimer, must be included in all copies of the Software, in
whole or in part, and all derivative works of the Software, unless such copies or derivative works
are solely in the form of machine-executable object code generated by a source language processor.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT
NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE, TITLE AND
NON-INFRINGEMENT. IN NO EVENT SHALL THE COPYRIGHT HOLDERS OR ANYONE DISTRIBUTING THE SOFTWARE
BE LIABLE FOR ANY DAMAGES OR OTHER LIABILITY, WHETHER IN CONTRACT, TORT OR OTHERWISE, ARISING
FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
```
