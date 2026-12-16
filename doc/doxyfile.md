# Doxyfile {#doxyfile}

A project's `Doxyfile` contains its Doxygen settings and includes the shared **COPACABANA** settings on its last
line.

The file is in the `SOURCE` directory of [`copa_setup_doxygen`](@ref copa_setup_doxygen), `doc/` by default. Doxygen
runs in that directory, so the relative paths in the `Doxyfile` resolve against it.

## Example

[`tools/new-project.py`](@ref starting-a-project) writes six settings and the `@INCLUDE` of the shared settings. `INPUT`
gives the sources, `INCLUDE_PATH` the directories that `#include` searches, and `EXAMPLE_PATH` those that `@include` and
`@godbolt` search. A project with a logo adds `PROJECT_LOGO = logo.svg`, with the file beside the `Doxyfile`.

`GENERATE_LATEX` is in neither file and keeps its [Doxygen default](https://www.doxygen.nl/manual/config.html), so a
project without `GENERATE_LATEX = NO` also gets LaTeX output in the `latex` directory of `DESTINATION`.

The script writes these settings, shown without the comments:

```
PROJECT_BRIEF          = "What the library does, in one line"
INPUT                  = ../include .
INCLUDE_PATH           = ../include
EXAMPLE_PATH           = ../test .
SEPARATE_MEMBER_PAGES  = YES
TOC_INCLUDE_HEADINGS   = 5
@INCLUDE               = $(DOXYGEN_ASSETS)/base.doxyfile
```

## Order of settings

The `@INCLUDE` line comes after the project's settings. A shared setting that the project sets before the line takes
the shared value, so the theme settings stay intact.

A project overrides a shared value with a setting after the line. Leave `QUIET`, `WARNINGS`, `WARN_AS_ERROR`, and
`WARN_LOGFILE` at their defaults: the [documentation workflow](@ref documentation-workflow) reads the warnings from
Doxygen's output.

Additions to a shared list go after the line:

```
@INCLUDE               = $(DOXYGEN_ASSETS)/base.doxyfile

HTML_EXTRA_FILES      += card.png
PREDEFINED            += "MYLIB_ABI=inline"
HTML_EXTRA_STYLESHEET += mine.css
```

## Project values

The shared settings are in `copacabana/cmake/asset/base.doxyfile`, which the `Doxyfile` includes through
`$(DOXYGEN_ASSETS)`. [`copa_setup_doxygen`](@ref copa_setup_doxygen) sets that variable, and the ones below, in
Doxygen's environment.

The project's values come from that environment and stay out of its `Doxyfile`:

| Setting | Value |
|---|---|
| `PROJECT_NAME` | CMake project name |
| `PROJECT_NUMBER` | `v` followed by the CMake project version |
| `OUTPUT_DIRECTORY` | `DESTINATION` of `copa_setup_doxygen`, where `HTML_OUTPUT = ./` writes the pages at its root |
| `GENERATE_TAGFILE` | `<project>.tag` in `DESTINATION` |
| `TAGFILES` | tag files that `copa_setup_doxygen` downloads from its `TAGFILES` argument |
| `PREDEFINED` | `<PROJECT>_DOXYGEN_INVOKED` |
| `STRIP_FROM_PATH` | `src/` and `include/` of the project |
| `STRIP_FROM_INC_PATH` | `include/` of the project |
| `HTML_COLORSTYLE_HUE`, `HTML_COLORSTYLE_SAT`, `HTML_COLORSTYLE_GAMMA` | `COLOR_HUE`, `COLOR_SATURATION` scaled from a percentage to the range 0 to 255, and `COLOR_GAMMA`, all arguments of `copa_setup_doxygen` |

`color.css` is generated from the same arguments, so the widgets that Doxygen tints match the color of the theme
stylesheet.

The `<PROJECT>_DOXYGEN_INVOKED` guard is defined while Doxygen runs, and code can test it to hide an implementation
from the pages.

## Theme

The theme is doxygen-awesome, in its sidebar-only variant:

| Setting | Value |
|---|---|
| `HTML_HEADER` | header generated from `base.html.in` |
| `HTML_FOOTER` | `footer.html` |
| `HTML_EXTRA_STYLESHEET` | `doxygen-awesome.css`, `doxygen-awesome-sidebar-only.css`, `custom.css`, and the generated `color.css` |
| `GENERATE_TREEVIEW`, `HTML_DYNAMIC_MENUS` | `YES` |
| `DISABLE_INDEX`, `FULL_SIDEBAR` | `NO` |
| `HTML_COLORSTYLE` | `LIGHT` |
| `HTML_COPY_CLIPBOARD` | `NO`, since doxygen-awesome adds a copy button |
| `PAGE_OUTLINE_PANEL` | `NO` |

The four sidebar settings are set even where they equal the Doxygen default, so a project that turns the index off
before the `@INCLUDE` still gets the theme value. A wrong value breaks the header without an error.

## Page content

A page shows only the documented interface:

| Settings | Value |
|---|---|
| `HIDE_UNDOC_CLASSES`, `HIDE_UNDOC_MEMBERS`, `INLINE_INHERITED_MEMB`, `SHOW_GROUPED_MEMB_INC` | `YES` |
| `EXTRACT_LOCAL_CLASSES`, `SHOW_INCLUDE_FILES`, `SHOW_USED_FILES`, `VERBATIM_HEADERS`, `SHOW_FILES` | `NO` |
| `CLASS_GRAPH`, `COLLABORATION_GRAPH`, `DIRECTORY_GRAPH`, `GROUP_GRAPHS`, `INCLUDE_GRAPH` | `NO` |
| `GENERATE_BUGLIST`, `GENERATE_TESTLIST`, `GENERATE_TODOLIST` | `NO` |
| `SORT_BRIEF_DOCS`, `SORT_GROUP_NAMES`, `CASE_SENSE_NAMES`, `RECURSIVE` | `YES` |
| `TAB_SIZE` | `2` |

With `MACRO_EXPANSION` and `EXPAND_ONLY_PREDEF` at `YES`, Doxygen expands only the macros in `PREDEFINED`, and the
other macros of an interface appear as written.

`INPUT_FILTER` runs `filter.py` on every source. Each name in a `_::` namespace is replaced by the token
`<project>_implementation_defined`, which `copacabana.js` displays as `/*implementation defined*/`.

`USE_MATHJAX` renders the formulas with MathJax 2.7.1, loaded from cdnjs.

## Aliases

`ALIASES` adds these commands:

| Alias | Expansion |
|---|---|
| `@godbolt`, with the path of an example | `@include` of the example |
| `@godbolt_todo`, with the path of an example | `@attention` that gives the path of the example still to be written |
| `@groupheader`, `@subgroupheader`, with a title | `h2` or `h3` heading of class `groupheader` |
| `@tab_begin`, `@tab` with a name, `@tab_end` | tabs that `doxygen-awesome-tabs.js` animates, one per `@tab` between `@tab_begin` and `@tab_end` |
| `@callable`, `@container`, `@iterator`, `@raiterator` | link to the named requirement on cppreference, with an optional argument in braces appended to the link text |
| `@regular`, `@semiregular`, `@swappable`, `@nullable` | link to the concept or named requirement on cppreference |

## Extra files

The files in `HTML_EXTRA_FILES` are copied beside the pages:

| File | Content |
|---|---|
| `godbolt.js` | button that sends a code fragment to Compiler Explorer |
| `godbolt-config.js` | libraries, compiler, and options of `copa_setup_doxygen` for Compiler Explorer |
| `copacabana.js` | rendering of `<project>_implementation_defined` |
| `doxygen-awesome-fragment-copy-button.js`, `doxygen-awesome-paragraph-link.js`, `doxygen-awesome-tabs.js` | copy button, paragraph links, and tabs of doxygen-awesome |
| `highlight.min.js`, `cmake.min.js` | highlight.js, with its CMake grammar |
| `compile-cost.html` | viewer of the [compile cost](@ref compile-cost) measurements |
