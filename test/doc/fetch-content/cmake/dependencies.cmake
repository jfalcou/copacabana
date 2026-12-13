##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
include(FetchContent)

FetchContent_Declare(
  copacabana GIT_REPOSITORY https://github.com/jfalcou/copacabana.git
  GIT_TAG 95054d7b00a79414ec717fdf0b770f7c9338b789 # v9.0.0
)
## [fetch-content]
FetchContent_MakeAvailable(copacabana)
set(COPACABANA_SOURCE_DIR ${copacabana_SOURCE_DIR})
## [fetch-content]

include(${COPACABANA_SOURCE_DIR}/copacabana/cmake/copacabana.cmake)
