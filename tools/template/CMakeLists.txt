##======================================================================================================================
##  SAMPLE - @brief@
##  Copyright : SAMPLE Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
cmake_minimum_required(VERSION 3.24)
project(sample LANGUAGES CXX)

##======================================================================================================================
include(${PROJECT_SOURCE_DIR}/cmake/dependencies.cmake)

##======================================================================================================================
## Project setup via copacabana
##======================================================================================================================
set(CMAKE_MODULE_PATH ${CMAKE_MODULE_PATH} ${PROJECT_SOURCE_DIR}/cmake ${COPACABANA_SOURCE_DIR}/copacabana/cmake)
include(${COPACABANA_SOURCE_DIR}/copacabana/cmake/copacabana.cmake)
copa_project_version(
  MAJOR 0
  MINOR 1
  PATCH 0
  REPOSITORY @remote@)

##======================================================================================================================
## Options, each remembered for the summary below
##======================================================================================================================
copa_add_option(SAMPLE_BUILD_TEST "Build tests for SAMPLE" ${PROJECT_IS_TOP_LEVEL} LABEL "Unit tests")
copa_add_option(SAMPLE_BUILD_DOCUMENTATION "Build Doxygen for SAMPLE" OFF LABEL "Doxygen")
copa_add_option(SAMPLE_ENABLE_SANITIZERS "Build tests with AddressSanitizer + UndefinedBehaviorSanitizer" OFF
                LABEL "Sanitizers")
copa_add_option(SAMPLE_ENABLE_COVERAGE "Build tests with code coverage instrumentation" OFF LABEL "Coverage")
copa_add_option(SAMPLE_COMPILE_COST "Measure what every test unit costs to compile" OFF LABEL "Compile cost")
copa_add_option(SAMPLE_EXTERNAL_DEPENDENCIES "Take dependencies from the environment instead of fetching them" OFF
                LABEL "External dependencies")

if(SAMPLE_BUILD_TEST)
  include(${PROJECT_SOURCE_DIR}/cmake/compiler.cmake)

  ## Where a package declared in dependencies.cmake is fetched: the option exists here and not before.
  ## sample_get_package(TTS)
endif()

##======================================================================================================================
## Summary Display, which the QUIET option of the project silences on its own. QUIET_OPTION is for the calls
## below.
##======================================================================================================================
copa_show_options()

if(NOT SAMPLE_QUIET)
  set(QUIET_OPTION "")
else()
  set(QUIET_OPTION "QUIET")
endif()

##======================================================================================================================
## Pre-commit hooks setup targets
##======================================================================================================================
copa_setup_precommit_hooks(${QUIET_OPTION})

##======================================================================================================================
## Install Process setup
##======================================================================================================================
copa_setup_install(
  LIBRARY sample
  FEATURES cxx_std_20
  DOC ${PROJECT_SOURCE_DIR}/LICENSE.md
  INCLUDE ${PROJECT_SOURCE_DIR}/include/sample)

##======================================================================================================================
## Setup doxygen
##======================================================================================================================
if(SAMPLE_BUILD_DOCUMENTATION)
  copa_setup_doxygen(
    ${QUIET_OPTION}
    TARGET sample-doxygen
    DESTINATION "${PROJECT_BINARY_DIR}/doc"
    GODBOLT_LIBRARIES sample
    COLOR_HUE 293
    COLOR_SATURATION 40)
endif()

##@if standalone@
##======================================================================================================================
## Standalone generation
##======================================================================================================================
copa_setup_standalone(
  QUIET
  FILE sample.hpp
  SOURCE include
  ROOT sample
  OUTPUT "${PROJECT_BINARY_DIR}")

##@endif@
##======================================================================================================================
## Tests setup
##======================================================================================================================
if(SAMPLE_BUILD_TEST)
  if(SAMPLE_ENABLE_SANITIZERS)
    copa_setup_sanitizers(sample_tests ENABLE_ASAN ENABLE_UBSAN)
  endif()

  enable_testing()
  add_subdirectory(test)

  # After the test targets exist, so the coverage targets can depend on them
  if(SAMPLE_ENABLE_COVERAGE)
    copa_setup_coverage(sample_tests)
  endif()

  # clang only: -fproc-stat-report is its flag. After the test targets, as the measurement rebuilds them.
  if(SAMPLE_COMPILE_COST)
    copa_setup_compile_cost(sample_tests)
  endif()
endif()
