##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
include(FetchContent)

FetchContent_Declare(
  copacabana GIT_REPOSITORY https://github.com/jfalcou/copacabana.git
  GIT_TAG 39bc073d522268fd195ba150b67787276d3554d2 # v10.0.0
)
## [fetch-content]
FetchContent_MakeAvailable(copacabana)
set(COPACABANA_SOURCE_DIR ${copacabana_SOURCE_DIR})
## [fetch-content]

include(${COPACABANA_SOURCE_DIR}/copacabana/cmake/copacabana.cmake)
