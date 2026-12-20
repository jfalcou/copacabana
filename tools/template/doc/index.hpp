//======================================================================================================================
/*
  SAMPLE - @brief@
  Copyright : SAMPLE Project Contributors
  SPDX-License-Identifier: BSL-1.0
*/
//======================================================================================================================
//! @mainpage Introduction
//!
//! **SAMPLE** is a header-only C++20 library, built with the
//! [COPACABANA](https://jfalcou.github.io/copacabana/) CMake functions.
//!
//! # Features
//!
//! - **Header-only**: the header `<sample/sample.hpp>` contains the whole library, and the CMake target
//!   `sample::sample` sets its include path and its C++ standard.
//! - **Version**: sample::version is the library version, as `major.minor.patch`.
//!
//! # Example
//!
//! sample::version is a `std::string_view`, which can be written to an output stream:
//!
//! @snippet doc/version.cpp version
//!
//! # Installation
//!
//! With [CPM.cmake](https://github.com/cpm-cmake/CPM.cmake):
//!
//! @code{.cmake}
//! CPMAddPackage(NAME sample GIT_REPOSITORY "@remote@.git" GIT_TAG main)
//! target_link_libraries(mine PRIVATE sample::sample)
//! @endcode
//!
//! The library is also available through [FetchContent, or as an installed copy](@remote@#installation).
//!
//! # Supported Compilers
//!
//! - C++ standard: C++20.
//! - Compilers:
//!   - GCC 15 and 16
//!   - Clang 22
//!   - Apple Clang, on macOS 15
//!   - MSVC and clang-cl, with Visual Studio 2022
//! - Dependencies: none
//!
//! # Documentation
//!
//! Every **SAMPLE** entity is in the namespace @ref sample.
//!
//! # Building and Testing
//!
//! @code{.sh}
//! cmake -S . -B build -G Ninja
//! cmake --build build --target sample-test
//! ctest --test-dir build
//! @endcode
//!
//! The build takes [CMake options](@remote@#building-and-testing), such as `SAMPLE_ENABLE_SANITIZERS`.
//!
//! # Contributing
//!
//! Bug reports and feature requests are filed as [issues](@remote@/issues).
//!
//! # License
//!
//! **SAMPLE** is distributed under the [Boost Software License, Version 1.0](@remote@/blob/main/LICENSE.md).
