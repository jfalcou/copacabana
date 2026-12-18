##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
## Installs each package a file declares by CPMDeclarePackage into a prefix, the way a package manager provides it.
## Run via 'cmake -DDEPENDENCIES=<file> -DSOURCE=<dir> -DPREFIX=<dir> [-DGENERATOR=<generator>] -P'.
##======================================================================================================================
file(READ "${DEPENDENCIES}" COPA_DEPENDENCIES)
string(REGEX REPLACE "#[^\n]*" "" COPA_DEPENDENCIES "${COPA_DEPENDENCIES}")
string(REGEX MATCHALL "CPMDeclarePackage\\([^)]*\\)" COPA_DECLARATIONS "${COPA_DEPENDENCIES}")

if(GENERATOR)
  set(COPA_GENERATOR -G "${GENERATOR}")
endif()

foreach(COPA_DECLARATION IN LISTS COPA_DECLARATIONS)
  string(REGEX REPLACE "^CPMDeclarePackage\\((.*)\\)$" "\\1" COPA_ARGUMENTS "${COPA_DECLARATION}")
  string(REGEX REPLACE "[\r\n\t]+" " " COPA_ARGUMENTS "${COPA_ARGUMENTS}")
  separate_arguments(COPA_ARGUMENTS UNIX_COMMAND "${COPA_ARGUMENTS}")
  cmake_parse_arguments(COPA_PACKAGE "" "NAME;GITHUB_REPOSITORY;GIT_REPOSITORY;GIT_TAG;VERSION;SYSTEM" "OPTIONS"
                        ${COPA_ARGUMENTS})

  if(NOT COPA_PACKAGE_NAME)
    list(GET COPA_PACKAGE_UNPARSED_ARGUMENTS 0 COPA_PACKAGE_NAME)
  endif()

  if(COPA_PACKAGE_GITHUB_REPOSITORY)
    set(COPA_PACKAGE_GIT_REPOSITORY "https://github.com/${COPA_PACKAGE_GITHUB_REPOSITORY}.git")
  endif()

  if(NOT COPA_PACKAGE_GIT_REPOSITORY OR NOT COPA_PACKAGE_GIT_TAG)
    message(FATAL_ERROR "[copacabana] - ${COPA_PACKAGE_NAME} needs a repository and a GIT_TAG to be installed")
  endif()

  set(COPA_DEFINITIONS "")
  foreach(COPA_OPTION IN LISTS COPA_PACKAGE_OPTIONS)
    string(REGEX REPLACE "^([^ ]+) +(.*)$" "-D\\1=\\2" COPA_OPTION "${COPA_OPTION}")
    list(APPEND COPA_DEFINITIONS "${COPA_OPTION}")
  endforeach()

  set(COPA_PACKAGE_SOURCE "${SOURCE}/${COPA_PACKAGE_NAME}")
  message(STATUS "[copacabana] - Installing ${COPA_PACKAGE_NAME} at ${COPA_PACKAGE_GIT_TAG}")
  execute_process(COMMAND git clone --quiet "${COPA_PACKAGE_GIT_REPOSITORY}" "${COPA_PACKAGE_SOURCE}"
                          COMMAND_ERROR_IS_FATAL ANY)
  execute_process(COMMAND git -C "${COPA_PACKAGE_SOURCE}" checkout --quiet "${COPA_PACKAGE_GIT_TAG}"
                          COMMAND_ERROR_IS_FATAL ANY)
  execute_process(COMMAND "${CMAKE_COMMAND}" -S "${COPA_PACKAGE_SOURCE}" -B "${COPA_PACKAGE_SOURCE}/build"
                          ${COPA_GENERATOR} -DCMAKE_BUILD_TYPE=Release ${COPA_DEFINITIONS} COMMAND_ERROR_IS_FATAL ANY)
  execute_process(COMMAND "${CMAKE_COMMAND}" --build "${COPA_PACKAGE_SOURCE}/build" COMMAND_ERROR_IS_FATAL ANY)
  execute_process(COMMAND "${CMAKE_COMMAND}" --install "${COPA_PACKAGE_SOURCE}/build" --prefix "${PREFIX}"
                          COMMAND_ERROR_IS_FATAL ANY)
endforeach()
