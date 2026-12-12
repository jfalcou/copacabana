##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
## The project test/arch-job.py counts the processes of a job on: four build steps and four tests, each one a pause
## that marks its start and its end in pauses.log.
cmake_minimum_required(VERSION 3.22)
project(slots LANGUAGES NONE)

enable_testing()

foreach(step 1 2 3 4)
  add_custom_target(step${step} ALL COMMAND sh ${CMAKE_SOURCE_DIR}/pause.sh COMMENT "[slots] - Pause ${step}")
  add_test(NAME step${step} COMMAND sh ${CMAKE_SOURCE_DIR}/pause.sh)
endforeach()
