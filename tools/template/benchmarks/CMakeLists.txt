##======================================================================================================================
##  SPDX-FileCopyrightText: SAMPLE Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
add_library(sample_bench INTERFACE)
target_link_libraries(sample_bench INTERFACE sample::sample tts::tts)

if(TARGET tts::benchmarks)
  target_link_libraries(sample_bench INTERFACE tts::benchmarks)
else()
  find_path(SAMPLE_NANOBENCH_INCLUDE_DIR nanobench.h)
  if(SAMPLE_NANOBENCH_INCLUDE_DIR)
    target_include_directories(sample_bench SYSTEM INTERFACE ${SAMPLE_NANOBENCH_INCLUDE_DIR})
  endif()
endif()

if(TARGET tts::benchmarks OR SAMPLE_NANOBENCH_INCLUDE_DIR)
  copa_glob_unit(
    QUIET
    PATTERN "runtime/*.cpp"
    DESTINATION benchmarks
    INTERFACE sample_bench
    TARGET sample-bench)
endif()

add_library(sample_compile_bench INTERFACE)
target_link_libraries(sample_compile_bench INTERFACE sample::sample)

copa_glob_unit(
  QUIET
  PATTERN "compile-time/*.cpp"
  DESTINATION benchmarks
  INTERFACE sample_compile_bench
  TARGET sample-compile-bench)
