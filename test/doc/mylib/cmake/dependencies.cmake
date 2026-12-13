##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
# cmake-format: off
## [cpm]
include(cmake/CPM.cmake)

CPMAddPackage(
  NAME COPACABANA
  GITHUB_REPOSITORY jfalcou/copacabana
  GIT_TAG 95054d7b00a79414ec717fdf0b770f7c9338b789 # v9.0.0
)

include(${COPACABANA_SOURCE_DIR}/copacabana/cmake/copacabana.cmake)
## [cpm]
# cmake-format: on
