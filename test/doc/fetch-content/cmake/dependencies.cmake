##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
include(FetchContent)

FetchContent_Declare(
  copacabana GIT_REPOSITORY https://github.com/jfalcou/copacabana.git
  GIT_TAG b008ece7487f0fad697b08ed5d586df9cc22b587 # v10.1.0
)
## [fetch-content]
FetchContent_MakeAvailable(copacabana)
set(COPACABANA_SOURCE_DIR ${copacabana_SOURCE_DIR})
## [fetch-content]

include(${COPACABANA_SOURCE_DIR}/copacabana/cmake/copacabana.cmake)
