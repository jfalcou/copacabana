##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
## The project test/arch-job.py reads the reports of a job on: one test, which each option stops at one stage.
cmake_minimum_required(VERSION 3.22)
project(sample LANGUAGES CXX)

option(SAMPLE_PREPARED "Require the setup script and the wrapper of the row" OFF)
option(SAMPLE_STOP "Stop the configure" OFF)
option(SAMPLE_BREAK "Break the build of the test" OFF)
option(SAMPLE_UNLINK "Break the link of the test" OFF)
option(SAMPLE_FAIL "Fail the test" OFF)
option(SAMPLE_LEAK "Leak memory in the test" OFF)
option(SAMPLE_EXTRA "Add a target to all that fails" OFF)

if(SAMPLE_PREPARED AND NOT ("$ENV{SAMPLE_SETUP}" AND "$ENV{SAMPLE_WRAPPED}"))
  message(FATAL_ERROR "[sample] - the configure ran without the setup script or the wrapper of its row")
endif()

if(SAMPLE_STOP)
  message(FATAL_ERROR "[sample] - SAMPLE_STOP is set")
endif()

include(CTest)

add_executable(answer answer.cpp)
foreach(stage BREAK UNLINK FAIL LEAK)
  if(SAMPLE_${stage})
    target_compile_definitions(answer PRIVATE SAMPLE_${stage})
  endif()
endforeach()

add_test(NAME answer COMMAND answer)

if(SAMPLE_EXTRA)
  add_custom_target(extra ALL COMMAND "${CMAKE_COMMAND}" -E false COMMENT "Fail the build of all")
endif()
