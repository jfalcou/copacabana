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
  GIT_TAG 39bc073d522268fd195ba150b67787276d3554d2 # v10.0.0
)

include(${COPACABANA_SOURCE_DIR}/copacabana/cmake/copacabana.cmake)
## [cpm]
# cmake-format: on
