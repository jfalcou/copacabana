##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================

##======================================================================================================================
## Record what every translation unit costs to compile and every executable to link, and report on it
##
## copa_setup_compile_cost( <target>
##                          [PREFIX   <name>] # Prefix of the generated targets, defaults to the lowercased project name
##                          [DEPENDS  <name>] # Target building the units to measure, defaults to <prefix>-test
##                          [BASELINE <csv>]  # An earlier measurement, else COPA_COMPILE_COST_BASELINE
##                          [EXCLUDE  <expr>] # Regex matching the unit targets to skip, else COPA_COMPILE_COST_EXCLUDE
##                        )
##
## Generates <prefix>-compile-cost, which drops the CSV and rebuilds DEPENDS from a clean tree, and
## <prefix>-compile-cost-report, which turns the CSV into compile-cost/summary.md for a job summary and
## compile-cost/<prefix>-compile-cost.md for every unit, both beside the CSV under the build tree.
##
## With EXCLUDE, the rebuild covers <prefix>-compile-cost-units: the units of DEPENDS the regex does not match.
##======================================================================================================================
function(copa_setup_compile_cost target)
  set(oneValueArgs PREFIX DEPENDS BASELINE EXCLUDE)
  cmake_parse_arguments(OPT "" "${oneValueArgs}" "" ${ARGN})

  copa_check_arguments()

  if(NOT OPT_PREFIX)
    string(TOLOWER "${PROJECT_NAME}" OPT_PREFIX)
  endif()

  if(NOT OPT_DEPENDS)
    set(OPT_DEPENDS "${OPT_PREFIX}-test")
  endif()

  if(NOT OPT_BASELINE AND COPA_COMPILE_COST_BASELINE)
    set(OPT_BASELINE "${COPA_COMPILE_COST_BASELINE}")
  endif()

  if(NOT OPT_EXCLUDE AND COPA_COMPILE_COST_EXCLUDE)
    set(OPT_EXCLUDE "${COPA_COMPILE_COST_EXCLUDE}")
  endif()

  if(NOT CMAKE_CXX_COMPILER_ID MATCHES "Clang")
    message(FATAL_ERROR "[${PROJECT_NAME}] - Compile cost requires Clang, ${CMAKE_CXX_COMPILER_ID} has no "
                        "-fproc-stat-report")
  endif()

  # A unit added to DEPENDS after this call is not measured.
  if(OPT_EXCLUDE)
    if(TARGET ${OPT_DEPENDS})
      get_target_property(UNITS ${OPT_DEPENDS} MANUALLY_ADDED_DEPENDENCIES)
    endif()

    if(NOT TARGET ${OPT_DEPENDS} OR NOT UNITS)
      message(FATAL_ERROR "[${PROJECT_NAME}] - ${OPT_DEPENDS} has no unit yet: with EXCLUDE, copa_setup_compile_cost "
                          "is called after the declaration of the units")
    endif()

    set(KEPT ${UNITS})
    list(FILTER KEPT EXCLUDE REGEX "${OPT_EXCLUDE}")

    if(NOT KEPT)
      message(FATAL_ERROR "[${PROJECT_NAME}] - '${OPT_EXCLUDE}' leaves no unit of ${OPT_DEPENDS} to measure")
    endif()

    list(LENGTH UNITS NB_UNITS)
    list(LENGTH KEPT NB_KEPT)
    add_custom_target(${OPT_PREFIX}-compile-cost-units COMMENT "[${PROJECT_NAME}] - Building the measured units")
    add_dependencies(${OPT_PREFIX}-compile-cost-units ${KEPT})
    message(STATUS "[${PROJECT_NAME}] - Compile cost measures ${NB_KEPT} of the ${NB_UNITS} units of ${OPT_DEPENDS}, "
                   "skipping '${OPT_EXCLUDE}'")
    set(OPT_DEPENDS ${OPT_PREFIX}-compile-cost-units)
  endif()

  set(COST_DIR "${PROJECT_BINARY_DIR}/compile-cost")
  set(COST_CSV "${COST_DIR}/${OPT_PREFIX}-compile-cost.csv")
  file(MAKE_DIRECTORY "${COST_DIR}")

  target_compile_options(${target} INTERFACE $<$<COMPILE_LANGUAGE:CXX>:-fproc-stat-report=${COST_CSV}>)

  ## The driver spawns the linker, which the same flag on the link line records under the linker's own name in the
  ## first column. Without it every executable of the suite links unmeasured.
  target_link_options(${target} INTERFACE -fproc-stat-report=${COST_CSV})

  # A multi-config generator files the objects under <target>.dir/<config>/, and that segment is build layout, not
  # something a reader recognises. A single-config generator has no such segment, and stripping one that is not there
  # does nothing.
  set(REPORT_COMMAND
      ${CMAKE_COMMAND} -E env python3 "${COPACABANA_SOURCE_DIR}/copacabana/cmake/asset/compile_cost.py" "${COST_CSV}"
      --title "${PROJECT_NAME} compile cost" --strip "$<CONFIG>/" --summary "${COST_DIR}/summary.md" --full
      "${COST_DIR}/${OPT_PREFIX}-compile-cost.md" --entry "${COST_DIR}/${OPT_PREFIX}-compile-cost.json")

  if(OPT_BASELINE)
    list(APPEND REPORT_COMMAND --baseline "${OPT_BASELINE}")
  endif()

  # clang appends, so a line left by an earlier build would be added to rather than replaced, and a unit the build
  # found up to date writes no line at all. A measurement recompiles what it measures.
  add_custom_target(
    ${OPT_PREFIX}-compile-cost
    COMMAND ${CMAKE_COMMAND} -E rm -f "${COST_CSV}"
    COMMAND ${CMAKE_COMMAND} --build "${CMAKE_BINARY_DIR}" --config $<CONFIG> --target ${OPT_DEPENDS} --clean-first
    WORKING_DIRECTORY "${PROJECT_BINARY_DIR}"
    COMMENT "[${PROJECT_NAME}] - Measuring what ${OPT_DEPENDS} costs to compile"
    VERBATIM)

  add_custom_target(
    ${OPT_PREFIX}-compile-cost-report
    COMMAND ${REPORT_COMMAND}
    WORKING_DIRECTORY "${PROJECT_BINARY_DIR}"
    COMMENT "[${PROJECT_NAME}] - Reporting compile cost in ${COST_DIR}"
    VERBATIM)

  add_dependencies(${OPT_PREFIX}-compile-cost-report ${OPT_PREFIX}-compile-cost)

  message(STATUS "[${PROJECT_NAME}] - Compile cost of target '${target}' recorded into ${COST_CSV}")
endfunction()

##======================================================================================================================
## Break down where the compile cost of a translation unit goes, and rank it across the build
##
## copa_setup_time_trace( <target>
##                        [PREFIX  <name>] # Prefix of the generated target, defaults to the lowercased project name
##                        [DEPENDS <name>] # Target building the units to trace, defaults to <prefix>-test
##                        [SCAN    <dir>]  # Tree the traces are collected from, defaults to <build>/test
##                      )
##
## Generates <prefix>-time-trace, which drops the traces and objects an earlier build left, rebuilds DEPENDS, and
## writes the ranking to time-trace/ under the build tree.
##
## Requires ClangBuildAnalyzer, taken from the path when it is there and built from source otherwise.
##======================================================================================================================
function(copa_setup_time_trace target)
  set(oneValueArgs PREFIX DEPENDS SCAN)
  cmake_parse_arguments(OPT "" "${oneValueArgs}" "" ${ARGN})

  copa_check_arguments()

  if(NOT OPT_PREFIX)
    string(TOLOWER "${PROJECT_NAME}" OPT_PREFIX)
  endif()

  if(NOT OPT_DEPENDS)
    set(OPT_DEPENDS "${OPT_PREFIX}-test")
  endif()

  # The test tree rather than the whole build directory: ClangBuildAnalyzer built from source drops its own sources
  # under _deps, and those ship thirty-odd JSON fixtures the aggregation would take for traces.
  if(NOT OPT_SCAN)
    set(OPT_SCAN "${PROJECT_BINARY_DIR}/test")
  endif()

  if(NOT CMAKE_CXX_COMPILER_ID MATCHES "Clang")
    message(FATAL_ERROR "[${PROJECT_NAME}] - Time trace requires Clang, ${CMAKE_CXX_COMPILER_ID} has no -ftime-trace")
  endif()

  target_compile_options(${target} INTERFACE $<$<COMPILE_LANGUAGE:CXX>:-ftime-trace>)

  find_program(CLANG_BUILD_ANALYZER_EXECUTABLE NAMES ClangBuildAnalyzer)

  if(CLANG_BUILD_ANALYZER_EXECUTABLE)
    set(ANALYZER "${CLANG_BUILD_ANALYZER_EXECUTABLE}")
    message(STATUS "[${PROJECT_NAME}] - Using ClangBuildAnalyzer from ${CLANG_BUILD_ANALYZER_EXECUTABLE}")
  else()
    # Its sources join the build but not the interface target, so they are compiled without -ftime-trace and leave no
    # trace of their own in the tree the analysis walks.
    include(FetchContent)
    FetchContent_Declare(
      ClangBuildAnalyzer
      GIT_REPOSITORY https://github.com/aras-p/ClangBuildAnalyzer.git
      GIT_TAG v1.6.0
      GIT_SHALLOW TRUE)
    FetchContent_MakeAvailable(ClangBuildAnalyzer)
    set(ANALYZER "$<TARGET_FILE:ClangBuildAnalyzer>")
    message(STATUS "[${PROJECT_NAME}] - ClangBuildAnalyzer 1.6.0 built from source")
  endif()

  set(TRACE_DIR "${PROJECT_BINARY_DIR}/time-trace")

  # The cleanup cannot be a target of its own: nothing orders a custom target before the build of another one, and a
  # tree where half the traces are left from an earlier build aggregates two states with nothing saying so.
  add_custom_target(
    ${OPT_PREFIX}-time-trace
    COMMAND ${CMAKE_COMMAND} -DTIME_TRACE_SCAN=${OPT_SCAN} -P
            "${COPACABANA_SOURCE_DIR}/copacabana/cmake/asset/reset_time_trace.cmake"
    COMMAND ${CMAKE_COMMAND} -E make_directory "${TRACE_DIR}"
    COMMAND ${CMAKE_COMMAND} --build "${CMAKE_BINARY_DIR}" --config $<CONFIG> --target ${OPT_DEPENDS}
    COMMAND ${ANALYZER} --all "${OPT_SCAN}" "${TRACE_DIR}/capture.bin"
    COMMAND ${ANALYZER} --analyze "${TRACE_DIR}/capture.bin"
    WORKING_DIRECTORY "${PROJECT_BINARY_DIR}"
    COMMENT "[${PROJECT_NAME}] - Building ${OPT_DEPENDS} with -ftime-trace, then analyzing into ${TRACE_DIR}"
    USES_TERMINAL VERBATIM)

  message(STATUS "[${PROJECT_NAME}] - Time trace of target '${target}' reported into ${TRACE_DIR}")
endfunction()

##======================================================================================================================
## Hold the heaviest units in a Ninja pool, so that a build never compiles more of them at once than the pool allows
##
## copa_setup_heavy_pool( LIST <file>   # Targets, one per line, as compile_cost.py --heavy writes them
##                        [POOL <name>] # Name of the Ninja pool, heavy by default
##                      )
##
## The depth is <PROJECT>_HEAVY_POOL, a cache variable each machine or job sets, 0 by default, which declares no pool.
## A target of the list that the configure never declares, a unit an option left out, is skipped.
##======================================================================================================================
function(copa_setup_heavy_pool)
  set(oneValueArgs LIST POOL)
  cmake_parse_arguments(OPT "" "${oneValueArgs}" "" ${ARGN})

  copa_check_arguments()

  if(NOT OPT_LIST)
    message(FATAL_ERROR "[${PROJECT_NAME}] - copa_setup_heavy_pool: LIST is required")
  endif()

  if(NOT OPT_POOL)
    set(OPT_POOL heavy)
  endif()

  string(TOUPPER "${PROJECT_NAME}" NAME)
  ## cmake-lint reads the name of the cache variable before the project name expands in it
  # cmake-lint: disable=C0103
  set(${NAME}_HEAVY_POOL 0 CACHE STRING "How many of the heaviest units may compile at once, 0 to not pool them")

  if(NOT ${NAME}_HEAVY_POOL GREATER 0)
    return()
  endif()

  file(STRINGS "${OPT_LIST}" HEAVY REGEX "^[^#]")
  set_property(GLOBAL APPEND PROPERTY JOB_POOLS ${OPT_POOL}=${${NAME}_HEAVY_POOL})
  set_property(GLOBAL PROPERTY COPA_HEAVY_TARGETS_${NAME} "${HEAVY}")

  # Do not call copa_apply_heavy_pool here: the units are declared after the options, by the test directory.
  # The EVAL fixes the arguments now, where a deferred call would read them at the end of the directory.
  cmake_language(
    EVAL CODE
    "cmake_language(DEFER DIRECTORY [[${PROJECT_SOURCE_DIR}]] CALL copa_apply_heavy_pool [[${NAME}]] [[${OPT_POOL}]])")
endfunction()

##======================================================================================================================
## The deferred half of copa_setup_heavy_pool: the targets of the list that the configure declared join the pool
##======================================================================================================================
function(copa_apply_heavy_pool name pool)
  get_property(HEAVY GLOBAL PROPERTY COPA_HEAVY_TARGETS_${name})
  set(COUNT 0)
  foreach(target IN LISTS HEAVY)
    if(TARGET ${target})
      set_target_properties(${target} PROPERTIES JOB_POOL_COMPILE ${pool})
      math(EXPR COUNT "${COUNT} + 1")
    endif()
  endforeach()

  if(CMAKE_GENERATOR MATCHES "Ninja")
    message(STATUS "[${PROJECT_NAME}] - ${COUNT} heavy targets compile ${${name}_HEAVY_POOL} at a time")
  else()
    message(STATUS "[${PROJECT_NAME}] - ${name}_HEAVY_POOL has no effect with the generator ${CMAKE_GENERATOR}")
  endif()
endfunction()
