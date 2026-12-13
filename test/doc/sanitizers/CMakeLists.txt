##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
cmake_minimum_required(VERSION 3.24)
project(mylib VERSION 1.2 LANGUAGES CXX)

include(cmake/dependencies.cmake)

copa_setup_install(LIBRARY mylib FEATURES cxx_std_20)

enable_testing()
add_subdirectory(test)

## [sanitizers]
add_library(mylib_tests INTERFACE)
target_link_libraries(mylib_tests INTERFACE mylib::mylib)

if(MYLIB_ENABLE_SANITIZERS)
  copa_setup_sanitizers(mylib_tests ENABLE_ASAN ENABLE_UBSAN)
endif()
## [sanitizers]
