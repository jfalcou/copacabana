##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
cmake_minimum_required(VERSION 3.24)
project(mylib LANGUAGES CXX)

include(cmake/dependencies.cmake)

## [version]
copa_project_version(
  MAJOR 1
  MINOR 2
  PATCH 3a
  REPOSITORY https://github.com/example/mylib)
## [version]

## [options]
copa_add_option(MYLIB_BUILD_TEST "Build the tests of MYLIB" ${PROJECT_IS_TOP_LEVEL} LABEL "Unit tests")
copa_add_option(MYLIB_COMPILE_COST "Measure what every test unit costs to compile" OFF)
copa_show_options()

# -- [mylib] - Building in Debug mode
# -- [mylib] - Unit tests   : ON (via MYLIB_BUILD_TEST)
# -- [mylib] - Compile cost : OFF (via MYLIB_COMPILE_COST)
## [options]

## [install]
copa_setup_install(
  LIBRARY mylib
  FEATURES cxx_std_20
  DOC ${PROJECT_SOURCE_DIR}/LICENSE.md
  INCLUDE ${PROJECT_SOURCE_DIR}/include/mylib)
## [install]

## [standalone]
copa_setup_standalone(
  FILE mylib.hpp
  SOURCE include
  ROOT mylib
  OUTPUT "${PROJECT_BINARY_DIR}")
## [standalone]

## [cpack]
copa_setup_cpack(
  VENDOR "MYLIB Project Contributors"
  DESCRIPTION "A header-only C++ library"
  LICENSE_FILE ${PROJECT_SOURCE_DIR}/LICENSE.md
  DEB_DEPENDENCIES "libc6 (>= 2.28)"
  RPM_DEPENDENCIES "glibc >= 2.28")
## [cpack]
