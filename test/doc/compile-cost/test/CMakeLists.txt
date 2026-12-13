##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
copa_glob_unit(QUIET PATTERN "unit/*.cpp" INTERFACE mylib_tests)
copa_glob_unit(QUIET PATTERN "doc/*.cpp" INTERFACE mylib_tests)
