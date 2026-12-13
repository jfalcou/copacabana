##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
## [samples]
copa_setup_test_targets()
copa_glob_unit(
  QUIET
  PATTERN "samples/*.cpp"
  INTERFACE mylib_tests
  TARGET mylib-samples)
add_dependencies(${PROJECT_TEST_TARGET} mylib-samples)
## [samples]

## [glob]
add_library(mylib_bench INTERFACE)
target_link_libraries(mylib_bench INTERFACE mylib::mylib)

copa_glob_unit(QUIET PATTERN "unit/*.cpp" INTERFACE mylib_tests)
copa_glob_unit(
  QUIET
  PATTERN "benchmarks/*.cpp"
  INTERFACE mylib_bench
  TARGET mylib-bench
  DESTINATION bench)
## [glob]

## [list]
copa_make_unit(QUIET FILES algorithm/sort.cpp tuple/apply.cpp INTERFACE mylib_tests)
## [list]

## [single]
copa_make_single_unit(NAME single/joined.cpp FILES single/main.cpp single/helper.cpp INTERFACE mylib_tests)
## [single]

## [failure]
copa_glob_failure_unit(QUIET PATTERN "failure/*.cpp" INTERFACE mylib_tests)
copa_make_failure_unit(QUIET FILE rejected.cpp INTERFACE mylib_tests)
## [failure]
