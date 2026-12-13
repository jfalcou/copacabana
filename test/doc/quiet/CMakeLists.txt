##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
cmake_minimum_required(VERSION 3.24)
project(mylib LANGUAGES CXX)

include(cmake/dependencies.cmake)

## [quiet]
copa_show_options()

if(MYLIB_QUIET)
  set(QUIET_OPTION QUIET)
endif()

copa_project_version(MAJOR 1 MINOR 2 ${QUIET_OPTION})
copa_setup_precommit_hooks(${QUIET_OPTION})
## [quiet]
