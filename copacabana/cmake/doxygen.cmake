##======================================================================================================================
##  Copacabana - Common CMake Package Tools
##  Copyright : Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================

include(FetchContent)

##======================================================================================================================
## Downloads what TAGFILES names and works out the paths the Doxyfile reads them from.
##======================================================================================================================
macro(copa_doxygen_tagfiles)
  ## Doxygen never fetches anything itself: a tagfile has to be on disk before the target runs, and the Doxyfile
  ## has to name a path. Both are worked out here from <name>=<url>, and reach the Doxyfile as DOXYGEN_TAGS.
  set(DOXYGEN_TAGS "")
  foreach(entry IN LISTS OPT_TAGFILES)
    if(NOT entry MATCHES "^([^=]+)=(.+)$")
      message(FATAL_ERROR "[${PROJECT_NAME}] - TAGFILES wants <name>=<url>, got '${entry}'")
    endif()
    set(TAG_NAME "${CMAKE_MATCH_1}")
    set(TAG_SITE "${CMAKE_MATCH_2}")
    string(REGEX REPLACE "/$" "" TAG_SITE "${TAG_SITE}")
    set(TAG_FILE "${DOXYGEN_GENERATED}/${TAG_NAME}.tag")

    ## Do not download onto TAG_FILE itself: a failed download empties it, and doxygen reads an empty tag file
    ## without a word, where the copy of an earlier configure still links.
    file(DOWNLOAD "${TAG_SITE}/${TAG_NAME}.tag" "${TAG_FILE}.part" STATUS TAG_STATUS INACTIVITY_TIMEOUT 30)
    list(GET TAG_STATUS 0 TAG_CODE)
    if(TAG_CODE EQUAL 0)
      file(RENAME "${TAG_FILE}.part" "${TAG_FILE}")
    else()
      file(REMOVE "${TAG_FILE}.part")
      message(WARNING "[${PROJECT_NAME}] - ${TAG_NAME}.tag could not be fetched (${TAG_STATUS}), "
                      "the ${TAG_NAME}:: links use the copy of an earlier configure, or are dead without one")
    endif()

    if(EXISTS "${TAG_FILE}")
      file(SIZE "${TAG_FILE}" TAG_SIZE)
      if(TAG_SIZE GREATER 0)
        string(APPEND DOXYGEN_TAGS " \"${TAG_FILE}=${TAG_SITE}\"")
      endif()
    endif()
  endforeach()
  string(STRIP "${DOXYGEN_TAGS}" DOXYGEN_TAGS)
endmacro()

##======================================================================================================================
## The two files copa_setup_doxygen generates into the output, from what its caller declared. Reads the OPT_ variables
## cmake_parse_arguments left in its caller's scope, and answers DOXYGEN_COLOR_SAT the same way.
##======================================================================================================================
macro(copa_doxygen_assets)
  ## One triplet, two consumers that had drifted apart: doxygen tints the widgets it generates from HTML_COLORSTYLE_*,
  ## and doxygen-awesome reads its own hsl() variables from a stylesheet. Writing both here is what keeps them the
  ## same colour: written by hand in two places they drift, and the stylesheet wins where the reader looks.
  ##
  ## The saturations are not the same number: doxygen's runs 0..255 where css writes a percentage.
  math(EXPR DOXYGEN_COLOR_SAT "(${OPT_COLOR_SATURATION} * 255 + 50) / 100")
  math(EXPR COLOR_DARK "${OPT_COLOR_LIGHTNESS} - 20")
  math(EXPR COLOR_LIGHT "${OPT_COLOR_LIGHTNESS} + 20")
  set(HS "${OPT_COLOR_HUE}, ${OPT_COLOR_SATURATION}%")
  set(NIGHT_COLORS
      "  --primary-dark-color: hsl(${HS}, 80%);
  --primary-color: hsl(${HS}, 65%);
  --primary-light-color: hsl(${HS}, 45%);
")
  file(
    GENERATE
    OUTPUT "${DOXYGEN_GENERATED}/color.css"
    CONTENT
      "html {
  --primary-dark-color: hsl(${HS}, ${COLOR_DARK}%);
  --primary-color: hsl(${HS}, ${OPT_COLOR_LIGHTNESS}%);
  --primary-light-color: hsl(${HS}, ${COLOR_LIGHT}%);

  --page-background-color: white;
  --page-foreground-color: hsl(${HS}, ${COLOR_DARK}%);
  --page-secondary-foreground-color: hsl(${HS}, ${OPT_COLOR_LIGHTNESS}%);
}

@media (prefers-color-scheme: dark) {
  html:not(.light-mode) {
${NIGHT_COLORS}  }
}

html.dark-mode {
${NIGHT_COLORS}}
")
endmacro()

##======================================================================================================================
## What copa_setup_doxygen falls back on when its caller says nothing. The colour triplet is doxygen's own default, so
## a project that never mentions colour gets the documentation doxygen would have given it.
##======================================================================================================================
macro(copa_doxygen_defaults)
  ## PROJECT_NAME is spelled either way from one project to the next, so the Doxyfile cannot derive a file name
  ## or a macro name from it directly. Both spellings go out instead.
  string(TOLOWER ${PROJECT_NAME} PROJECT_LOWER)
  string(TOUPPER ${PROJECT_NAME} PROJECT_UPPER)

  if(NOT DEFINED OPT_TARGET)
    string(TOLOWER ${PROJECT_NAME} NAME)
    set(OPT_TARGET "${NAME}-doxygen")
  endif()

  if(NOT DEFINED OPT_SOURCE)
    set(OPT_SOURCE "${PROJECT_SOURCE_DIR}/doc")
  endif()

  if(NOT DEFINED OPT_DESTINATION)
    set(OPT_DESTINATION "${PROJECT_BINARY_DIR}/docs")
  endif()

  if(NOT DEFINED OPT_HIDDEN_NAMESPACES)
    set(OPT_HIDDEN_NAMESPACES _)
  endif()

  if(NOT DEFINED OPT_GODBOLT_COMPILER)
    set(OPT_GODBOLT_COMPILER "clang1600")
  endif()

  if(NOT DEFINED OPT_GODBOLT_OPTIONS)
    set(OPT_GODBOLT_OPTIONS "-O3 -std=c++20 -DNDEBUG")
  endif()

  ## Doxygen's own defaults, so a project that says nothing about colour gets what doxygen would have given it.
  if(NOT DEFINED OPT_COLOR_HUE)
    set(OPT_COLOR_HUE 220)
  endif()

  if(NOT DEFINED OPT_COLOR_SATURATION)
    set(OPT_COLOR_SATURATION 39)
  endif()

  if(NOT DEFINED OPT_COLOR_LIGHTNESS)
    set(OPT_COLOR_LIGHTNESS 45)
  endif()

  if(NOT DEFINED OPT_COLOR_GAMMA)
    set(OPT_COLOR_GAMMA 80)
  endif()
endmacro()

##======================================================================================================================
## Where the reader finds the series of measurements, derived from where the project lives
##
## The raw view of the ct-measures branch needs no token on a public repository. A project hosted elsewhere, or one
## that never said where it lives, leaves it empty and the reader hides its curve.
##======================================================================================================================
function(copa_doxygen_measures_url)
  set(COPA_MEASURES_URL "" PARENT_SCOPE)

  if(COPA_PROJECT_REPOSITORY MATCHES "github.com[:/]([^/]+)/([^/]+)")
    ## Both captures are read first: a string(REGEX) of its own rewrites CMAKE_MATCH_*.
    set(OWNER "${CMAKE_MATCH_1}")
    string(REGEX REPLACE "\\.git$" "" REPO "${CMAKE_MATCH_2}")
    set(COPA_MEASURES_URL "https://raw.githubusercontent.com/${OWNER}/${REPO}/ct-measures" PARENT_SCOPE)
  endif()
endfunction()

##======================================================================================================================
function(copa_doxygen_excluded)
  foreach(NAME IN LISTS OPT_HIDDEN_NAMESPACES)
    if(NOT NAME MATCHES "^[A-Za-z_][A-Za-z0-9_]*$")
      message(FATAL_ERROR "[${PROJECT_NAME}] - HIDDEN_NAMESPACES wants namespace names, got '${NAME}'")
    endif()
  endforeach()
  string(JOIN "|" HIDDEN ${OPT_HIDDEN_NAMESPACES})
  string(JOIN "," DOXYGEN_HIDDEN ${OPT_HIDDEN_NAMESPACES})
  set(DOXYGEN_HIDDEN "${DOXYGEN_HIDDEN}" PARENT_SCOPE)

  set(PATTERN "namespace[ \t]+(([A-Za-z_][A-Za-z0-9_]*::)*(${HIDDEN}))([ \t{]|$)")
  file(GLOB_RECURSE HEADERS "${PROJECT_SOURCE_DIR}/include/*.hpp" "${PROJECT_SOURCE_DIR}/include/*.h")

  set(NAMESPACES "")
  foreach(HEADER IN LISTS HEADERS)
    file(STRINGS "${HEADER}" LINES REGEX "${PATTERN}")
    foreach(LINE IN LISTS LINES)
      if(LINE MATCHES "${PATTERN}")
        list(APPEND NAMESPACES "${CMAKE_MATCH_1}")
      endif()
    endforeach()
  endforeach()
  list(REMOVE_DUPLICATES NAMESPACES)
  list(SORT NAMESPACES)

  set(SYMBOLS "")
  foreach(NAMESPACE IN LISTS NAMESPACES)
    list(APPEND SYMBOLS "${NAMESPACE}" "${NAMESPACE}::*")
  endforeach()
  string(JOIN " " DOXYGEN_EXCLUDED ${SYMBOLS})
  set(DOXYGEN_EXCLUDED "${DOXYGEN_EXCLUDED}" PARENT_SCOPE)
endfunction()

##======================================================================================================================
## Add Doxygen building target
##======================================================================================================================
function(copa_setup_doxygen)
  set(options QUIET)
  set(oneValueArgs
      SOURCE
      DESTINATION
      TARGET
      GODBOLT_COMPILER
      GODBOLT_OPTIONS
      COLOR_HUE
      COLOR_SATURATION
      COLOR_LIGHTNESS
      COLOR_GAMMA)
  set(multiValueArgs GODBOLT_LIBRARIES TAGFILES HIDDEN_NAMESPACES)
  cmake_parse_arguments(OPT "${options}" "${oneValueArgs}" "${multiValueArgs}" ${ARGN})

  copa_check_arguments()

  if(OPT_QUIET)
    find_package(Doxygen QUIET)
  else()
    find_package(Doxygen)
  endif()

  copa_doxygen_defaults()

  if(DOXYGEN_FOUND)
    if(NOT OPT_QUIET)
      message(STATUS "[${PROJECT_NAME}] - Doxygen available via the ${OPT_TARGET} target")
    endif()

    ## The stylesheet is of no use without doxygen, and this is the only place that reads it, so a project that never
    ## asks for documentation - or that has no doxygen to run - downloads nothing.
    FetchContent_Declare(
      doxygen-awesome-css URL https://github.com/jothepro/doxygen-awesome-css/archive/refs/tags/v2.4.2.zip
                              DOWNLOAD_EXTRACT_TIMESTAMP TRUE)
    FetchContent_Declare(highlight-js URL https://registry.npmjs.org/@highlightjs/cdn-assets/-/cdn-assets-11.12.0.tgz
                                          DOWNLOAD_EXTRACT_TIMESTAMP TRUE)
    FetchContent_MakeAvailable(doxygen-awesome-css highlight-js)
    FetchContent_GetProperties(doxygen-awesome-css SOURCE_DIR AWESOME_CSS_DIR)
    FetchContent_GetProperties(highlight-js SOURCE_DIR HIGHLIGHT_JS_DIR)

    ## Compiler Explorer loads the libraries in the order given, and a snippet needs every one it includes: a project
    ## built on another does not compile there without it beside. The shared header reads this rather than naming
    ## them, so one header serves every project.
    string(JOIN ":" GODBOLT_LIBRARIES ${OPT_GODBOLT_LIBRARIES})

    ## Where copacabana writes what it makes, outside what doxygen publishes.
    set(DOXYGEN_GENERATED "${CMAKE_CURRENT_BINARY_DIR}/copa-doxygen")

    ## Written here rather than in the output, which HTML_EXTRA_FILES then copies on every run: generated straight
    ## into the output, the file appears once and a cleaned output never gets it back.
    file(
      GENERATE
      OUTPUT "${DOXYGEN_GENERATED}/godbolt-config.js"
      CONTENT "const GODBOLT_LIBRARIES = \"${GODBOLT_LIBRARIES}\"\n\
const GODBOLT_COMPILER  = \"${OPT_GODBOLT_COMPILER}\"\n\
const GODBOLT_OPTIONS   = \"${OPT_GODBOLT_OPTIONS}\"\n")

    copa_doxygen_tagfiles()

    ## doxygen expands $(VAR) in a Doxyfile, never in a header, so the header is configured rather than read.
    ## Drawn only when copa_project_version was told where the project lives. A corner pointing at a guess is worse
    ## than no corner, and the repository is said once rather than twice.
    set(COPA_GITHUB_CORNER "")
    if(COPA_PROJECT_REPOSITORY)
      set(COPA_PROJECT_URL "${COPA_PROJECT_REPOSITORY}")
      configure_file("${COPACABANA_SOURCE_DIR}/copacabana/cmake/asset/github-corner.html.in"
                     "${DOXYGEN_GENERATED}/github-corner.html" @ONLY)
      file(READ "${DOXYGEN_GENERATED}/github-corner.html" COPA_GITHUB_CORNER)
    endif()

    ## Anything a project wants in the <head> and copacabana cannot work out: the Open Graph and Twitter tags a link
    ## to these pages unfurls into are prose about the project and absolute URLs to where it is published, so they
    ## are written by the project and dropped beside its Doxyfile. Without the file the head is what it has always
    ## been, rather than a set of empty tags.
    set(COPA_EXTRA_HEAD "")
    if(EXISTS "${OPT_SOURCE}/head.html")
      file(READ "${OPT_SOURCE}/head.html" COPA_EXTRA_HEAD)
      set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${OPT_SOURCE}/head.html")
    endif()
    configure_file("${COPACABANA_SOURCE_DIR}/copacabana/cmake/asset/base.html.in" "${DOXYGEN_GENERATED}/base.html"
                   @ONLY)

    ## The compile cost reader carries the project's name in its title, and nothing else of the project: the colours
    ## reach it through color.css once it sits beside the pages.
    ##
    ## Where the series of measurements is read from, when the project keeps one: the raw view of the ct-measures
    ## branch, which needs no token on a public repository. Left empty, the reader hides its curve.
    copa_doxygen_measures_url()
    copa_doxygen_excluded()

    configure_file("${COPACABANA_SOURCE_DIR}/copacabana/cmake/asset/compile-cost.html.in"
                   "${DOXYGEN_GENERATED}/compile-cost.html" @ONLY)

    copa_doxygen_assets()

    set(DOXYGEN_CONFIG ${OPT_SOURCE}/Doxyfile)

    add_custom_target(
      ${OPT_TARGET}
      ## Through cmake -E env and not a VAR=value prefix: VERBATIM quotes a value holding a space whole, which a shell
      ## then reads as the name of a command, and cmd.exe takes no such prefix at all.
      COMMAND
        ${CMAKE_COMMAND} -E env "DOXYGEN_OUPUT=${OPT_DESTINATION}" "DOXYGEN_PROJECT_NAME=${PROJECT_NAME}"
        "DOXYGEN_PROJECT_VERSION=${PROJECT_VERSION}" "DOXYGEN_ASSETS=${COPACABANA_SOURCE_DIR}/copacabana/cmake/asset"
        "AWESOME_ASSETS=${AWESOME_CSS_DIR}" "HIGHLIGHT_ASSETS=${HIGHLIGHT_JS_DIR}"
        "DOXYGEN_PROJECT_LOWER=${PROJECT_LOWER}" "DOXYGEN_PROJECT_UPPER=${PROJECT_UPPER}"
        "DOXYGEN_COLOR_HUE=${OPT_COLOR_HUE}" "DOXYGEN_COLOR_SAT=${DOXYGEN_COLOR_SAT}"
        "DOXYGEN_COLOR_GAMMA=${OPT_COLOR_GAMMA}" "DOXYGEN_STRIP=${PROJECT_SOURCE_DIR}"
        "DOXYGEN_GENERATED=${DOXYGEN_GENERATED}" "DOXYGEN_TAGS=${DOXYGEN_TAGS}" "DOXYGEN_EXCLUDED=${DOXYGEN_EXCLUDED}"
        "DOXYGEN_HIDDEN=${DOXYGEN_HIDDEN}" ${DOXYGEN_EXECUTABLE} ${DOXYGEN_CONFIG}
      WORKING_DIRECTORY ${OPT_SOURCE}
      COMMENT "[${PROJECT_NAME}] - Generating API documentation with Doxygen"
      VERBATIM)

    ## Reading a tagfile also hands doxygen every symbol the other project documents, which then fills this one's
    ## search box, where most of the results then lead somewhere else. Doxygen has no setting for it, so the generated
    ## index is trimmed once the pages are written.
    if(OPT_TAGFILES)
      add_custom_command(
        TARGET ${OPT_TARGET}
        POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E env python3
                "${COPACABANA_SOURCE_DIR}/copacabana/cmake/asset/strip_external_search.py" "${OPT_DESTINATION}/search"
        COMMENT "[${PROJECT_NAME}] - Dropping the external symbols from the search index"
        VERBATIM)
    endif()

    set(PROJECT_DOXYGEN_SOURCE_DIR ${OPT_SOURCE} PARENT_SCOPE)
    set(PROJECT_DOXYGEN_OUTPUT_DIR ${OPT_DESTINATION} PARENT_SCOPE)

  else()
    message(STATUS "[${PROJECT_NAME}] - Doxygen need to be installed to generate the doxygen documentation")
  endif(DOXYGEN_FOUND)

endfunction()
