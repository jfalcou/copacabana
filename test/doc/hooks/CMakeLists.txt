##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
cmake_minimum_required(VERSION 3.24)
project(mylib LANGUAGES CXX)

include(cmake/dependencies.cmake)

## [hooks]
copa_setup_precommit_hooks()
## [hooks]
