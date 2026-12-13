##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
cmake_minimum_required(VERSION 3.24)
project(app LANGUAGES CXX)

add_executable(app app.cpp)

## [consumer]
find_package(mylib 1.2 CONFIG REQUIRED)
target_link_libraries(app PRIVATE mylib::mylib)
## [consumer]
