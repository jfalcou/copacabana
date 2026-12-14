##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
## [root]
cmake_minimum_required(VERSION 3.24)
project(mylib LANGUAGES CXX)

include(cmake/dependencies.cmake)

copa_project_version(MAJOR 1 MINOR 2 REPOSITORY https://github.com/example/mylib)

copa_add_option(MYLIB_BUILD_TEST "Build the tests of MYLIB" ${PROJECT_IS_TOP_LEVEL} LABEL "Unit tests")
copa_show_options()

copa_setup_install(
  LIBRARY mylib
  FEATURES cxx_std_20
  DOC ${PROJECT_SOURCE_DIR}/LICENSE.md
  INCLUDE ${PROJECT_SOURCE_DIR}/include/mylib)

if(MYLIB_BUILD_TEST)
  add_library(mylib_tests INTERFACE)
  target_link_libraries(mylib_tests INTERFACE mylib::mylib)

  enable_testing()
  add_subdirectory(test)
endif()
## [root]
