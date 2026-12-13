##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
cmake_minimum_required(VERSION 3.24)
project(mylib VERSION 1.2 LANGUAGES CXX)

include(cmake/dependencies.cmake)

copa_setup_install(LIBRARY mylib FEATURES cxx_std_20)

## [compile-cost]
add_library(mylib_tests INTERFACE)
target_link_libraries(mylib_tests INTERFACE mylib::mylib)

enable_testing()
add_subdirectory(test)

if(MYLIB_COMPILE_COST)
  copa_setup_compile_cost(mylib_tests EXCLUDE "^doc\\.")
endif()
## [compile-cost]

if(MYLIB_TIME_TRACE)
  ## [time-trace]
  copa_setup_time_trace(mylib_tests)
  ## [time-trace]
endif()

## [heavy-pool]
copa_setup_heavy_pool(LIST ${PROJECT_SOURCE_DIR}/cmake/heavy-units.txt)
## [heavy-pool]
