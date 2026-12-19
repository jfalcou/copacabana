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
  VERSION 10.0.0
  GIT_TAG b008ece7487f0fad697b08ed5d586df9cc22b587 # v10.1.0
)

include(${COPACABANA_SOURCE_DIR}/copacabana/cmake/copacabana.cmake)
## [cpm]
# cmake-format: on
