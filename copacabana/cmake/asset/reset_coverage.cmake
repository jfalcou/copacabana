##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
## Drops the counters of a previous run, and the notes of a unit whose source is gone.
## Run via 'cmake -DCOVERAGE_BUILD_DIR=<dir> -DCOVERAGE_SOURCE_DIR=<dir> -P'.
##======================================================================================================================
file(GLOB_RECURSE COPA_STALE_COUNTERS "${COVERAGE_BUILD_DIR}/*.gcda")

file(GLOB_RECURSE COPA_NOTES "${COVERAGE_BUILD_DIR}/*.gcno")
foreach(COPA_NOTE IN LISTS COPA_NOTES)
  if(COPA_NOTE MATCHES "^(.*)/CMakeFiles/[^/]+\\.dir/(.+)\\.gcno$")
    set(COPA_UNIT "${CMAKE_MATCH_2}")
    file(RELATIVE_PATH COPA_DIRECTORY "${COVERAGE_BUILD_DIR}" "${CMAKE_MATCH_1}")
    set(COPA_SOURCE "${COVERAGE_SOURCE_DIR}/${COPA_DIRECTORY}/${COPA_UNIT}")
    get_filename_component(COPA_SOURCE_DIR "${COPA_SOURCE}" DIRECTORY)
    if(IS_DIRECTORY "${COPA_SOURCE_DIR}" AND NOT EXISTS "${COPA_SOURCE}")
      list(APPEND COPA_STALE_COUNTERS "${COPA_NOTE}")
    endif()
  endif()
endforeach()

if(COPA_STALE_COUNTERS)
  file(REMOVE ${COPA_STALE_COUNTERS})
endif()
