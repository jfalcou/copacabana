##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
cmake_minimum_required(VERSION 3.24)
project(mylib VERSION 1.2 LANGUAGES CXX)

include(cmake/dependencies.cmake)

copa_setup_install(LIBRARY mylib FEATURES cxx_std_20)

## [workflow]
copa_add_option(MYLIB_BUILD_DOCUMENTATION "Build the Doxygen site of MYLIB" OFF)

if(MYLIB_BUILD_DOCUMENTATION)
  copa_setup_doxygen(TARGET mylib-doxygen DESTINATION "${PROJECT_BINARY_DIR}/doc")
endif()
## [workflow]
