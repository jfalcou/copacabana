##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
## [pch]
copa_setup_pch(TARGET mylib INTERFACES mylib_tests HEADERS include/mylib/mylib.hpp)
copa_glob_unit(
  QUIET
  PATTERN "unit/*.cpp"
  INTERFACE mylib_tests
  PCH ${PROJECT_PCH_TARGET})
## [pch]
