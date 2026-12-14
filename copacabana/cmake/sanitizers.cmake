##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================

##======================================================================================================================
## The flags a compiler wants for the sanitizers asked for, or nothing when it knows none of them
##
## copa_sanitizer_flags(<out> [ENABLE_ASAN] [ENABLE_UBSAN] [ENABLE_TSAN] [ENABLE_MSAN])
##======================================================================================================================
function(copa_sanitizer_flags out)
  set(options ENABLE_ASAN ENABLE_UBSAN ENABLE_TSAN ENABLE_MSAN)
  cmake_parse_arguments(OPT "${options}" "" "" ${ARGN})

  copa_check_arguments()

  set(SANITIZER_FLAGS "")

  if(CMAKE_CXX_COMPILER_ID MATCHES "Clang" OR CMAKE_CXX_COMPILER_ID MATCHES "GNU")
    if(OPT_ENABLE_ASAN)
      list(APPEND SANITIZER_FLAGS "-fsanitize=address")
    endif()

    if(OPT_ENABLE_UBSAN)
      list(APPEND SANITIZER_FLAGS "-fsanitize=undefined" "-fno-sanitize-recover=undefined")
    endif()

    if(OPT_ENABLE_TSAN)
      if(OPT_ENABLE_ASAN)
        message(FATAL_ERROR "[${PROJECT_NAME}] - ThreadSanitizer cannot be combined with AddressSanitizer")
      endif()
      if(OPT_ENABLE_MSAN)
        message(FATAL_ERROR "[${PROJECT_NAME}] - ThreadSanitizer cannot be combined with MemorySanitizer")
      endif()
      list(APPEND SANITIZER_FLAGS "-fsanitize=thread")
    endif()

    if(OPT_ENABLE_MSAN)
      if(CMAKE_CXX_COMPILER_ID MATCHES "GNU")
        message(FATAL_ERROR "[${PROJECT_NAME}] - MemorySanitizer is supported by Clang alone")
      endif()
      if(OPT_ENABLE_ASAN)
        message(FATAL_ERROR "[${PROJECT_NAME}] - MemorySanitizer cannot be combined with AddressSanitizer")
      endif()
      list(APPEND SANITIZER_FLAGS "-fsanitize=memory")
    endif()
  elseif(CMAKE_CXX_COMPILER_ID MATCHES "MSVC")
    if(OPT_ENABLE_ASAN)
      ## /Z7 rather than /Zi: the debug information goes in the object files, so the targets built side by side do not
      ## write one PDB at once. Without it MSVC says C5072 and reports its findings with no symbol and no line.
      list(APPEND SANITIZER_FLAGS "/fsanitize=address" "/Z7")
    endif()
    if(OPT_ENABLE_UBSAN OR OPT_ENABLE_TSAN OR OPT_ENABLE_MSAN)
      message(WARNING "[${PROJECT_NAME}] - MSVC currently only supports AddressSanitizer (ASan)")
    endif()
  endif()

  set(${out} "${SANITIZER_FLAGS}" PARENT_SCOPE)
endfunction()

##======================================================================================================================
## Setup Sanitizers for a given target
##======================================================================================================================
function(copa_setup_sanitizers target)
  cmake_parse_arguments(OPT "ENABLE_ASAN;ENABLE_UBSAN;ENABLE_TSAN;ENABLE_MSAN" "" "" ${ARGN})

  copa_check_arguments()

  copa_sanitizer_flags(SANITIZER_FLAGS ${ARGN})

  if(SANITIZER_FLAGS)
    target_compile_options(${target} INTERFACE ${SANITIZER_FLAGS})
    if(MSVC)
      ## /DEBUG turns the object debug information into a PDB the ASan runtime reads, which is LNK4302.
      target_link_options(${target} INTERFACE "/INCREMENTAL:NO" "/DEBUG")
    else()
      target_link_options(${target} INTERFACE ${SANITIZER_FLAGS})
    endif()
    message(STATUS "[${PROJECT_NAME}] - Enabled sanitizers for target '${target}': ${SANITIZER_FLAGS}")
  endif()

endfunction()
