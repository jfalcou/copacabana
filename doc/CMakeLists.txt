##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
## The Doxygen site of copacabana, built by the copa_setup_doxygen of the checkout around this directory.
cmake_minimum_required(VERSION 3.24)
project(copacabana LANGUAGES CXX)

get_filename_component(COPACABANA_SOURCE_DIR "${CMAKE_CURRENT_SOURCE_DIR}/.." ABSOLUTE)
include(${COPACABANA_SOURCE_DIR}/copacabana/cmake/copacabana.cmake)

copa_project_version(QUIET REPOSITORY https://github.com/jfalcou/copacabana)

copa_setup_doxygen(
  QUIET
  TARGET copacabana-doxygen
  SOURCE "${PROJECT_SOURCE_DIR}"
  DESTINATION "${PROJECT_BINARY_DIR}/doc"
  COLOR_HUE 30
  COLOR_SATURATION 75
  COLOR_LIGHTNESS 45)
