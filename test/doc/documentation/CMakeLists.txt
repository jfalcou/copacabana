##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
cmake_minimum_required(VERSION 3.24)
project(mylib VERSION 1.2 LANGUAGES CXX)

include(cmake/dependencies.cmake)

copa_setup_install(LIBRARY mylib FEATURES cxx_std_20)

## [doxygen]
copa_setup_doxygen(
  DESTINATION "${PROJECT_BINARY_DIR}/doc"
  TAGFILES mathlib=https://example.github.io/mathlib
  GODBOLT_LIBRARIES mylib mathlib
  COLOR_HUE 293
  COLOR_SATURATION 40)
## [doxygen]
