# Documentation and tooling {#documentation-and-tooling}

Three functions of **COPACABANA** add a Doxygen site, a precompiled header for test units, and a target that installs
git hooks.

## copa_setup_doxygen {#copa_setup_doxygen}

`copa_setup_doxygen` adds a target that builds a Doxygen site, styled by
[doxygen-awesome-css](https://github.com/jothepro/doxygen-awesome-css).

```cmake
copa_setup_doxygen( [SOURCE <dir>] [DESTINATION <dir>] [TARGET <name>]
                    [TAGFILES <name>=<url>...]
                    [GODBOLT_LIBRARIES <lib>...] [GODBOLT_COMPILER <id>] [GODBOLT_OPTIONS <flags>]
                    [COLOR_HUE <n>] [COLOR_SATURATION <n>] [COLOR_LIGHTNESS <n>] [COLOR_GAMMA <n>]
                    [QUIET]
                  )
```

**Parameters**

| Name | Default | Effect |
|---|---|---|
| `SOURCE` | `<source>/doc` | directory of the `Doxyfile`, in which Doxygen runs |
| `DESTINATION` | `<build>/docs` | directory of the generated pages |
| `TARGET` | `<project>-doxygen` | name of the target |
| `TAGFILES` | none | other Doxygen sites to link to, each given as `<name>=<url>` |
| `GODBOLT_LIBRARIES` | none | libraries loaded by Compiler Explorer, at `trunk` unless a version follows an `@` |
| `GODBOLT_COMPILER` | `clang1600` | Compiler Explorer identifier of a compiler |
| `GODBOLT_OPTIONS` | `-O3 -std=c++20 -DNDEBUG` | options passed to that compiler |
| `COLOR_HUE` | `220` | hue of the theme, in degrees |
| `COLOR_SATURATION` | `39` | saturation of the theme, as a percentage |
| `COLOR_LIGHTNESS` | `45` | lightness of the theme, as a percentage |
| `COLOR_GAMMA` | `80` | `HTML_COLORSTYLE_GAMMA` of Doxygen |
| `QUIET` | off | no status message |

**Creates**

- the target, which runs Doxygen on `<SOURCE>/Doxyfile`
- in `DESTINATION`, next to the pages:
  - `<project>.tag`, a tag file that other projects can pass to `TAGFILES`
  - `compile-cost.html`, which displays a measurement of [`copa_setup_compile_cost`](@ref copa_setup_compile_cost)

**Sets**

- `PROJECT_DOXYGEN_SOURCE_DIR` and `PROJECT_DOXYGEN_OUTPUT_DIR` in the calling scope, from `SOURCE` and `DESTINATION`

**Requires**

- Doxygen. If it is not found, no target is created, and a status message is printed.
- `python3`, which runs the input filter of the shared settings
- network access during the first configure, which downloads doxygen-awesome-css 2.4.2 and highlight.js 11.12.0
- a `Doxyfile` that includes the shared settings. If it is missing, the target fails.

  @snippet mylib/doc/Doxyfile doxyfile

**Notes**

- If a site is deployed by the [documentation workflow](@ref documentation-workflow), `TARGET` must keep its default
  value and `DESTINATION` must be `${PROJECT_BINARY_DIR}/doc`.
- If a setting belongs to the [shared settings](https://github.com/jfalcou/copacabana/wiki/The-Doxyfile), a project can
  change it only after the `@INCLUDE` line.
- The main page of a site is a Markdown file of `INPUT` that starts with `@mainpage` and a title. Without one, the main
  page is empty.
- For each entry of `TAGFILES`, `<url>/<name>.tag` is downloaded during a configure. If a download fails, a warning is
  printed, and a copy from an earlier configure is used if there is one.
- Symbols of `TAGFILES` can be linked to, but are removed from the search results of a site.
- A block that defines `main` is run on Compiler Explorer when the page loads, and its output is displayed below. A
  button opens it in Compiler Explorer.
- CMake, shell, YAML, and JSON blocks are highlighted by [highlight.js](https://highlightjs.org). The language of a block
  is the one given to its fence or to `@code`, or is found from the file name in `@snippet` and `@include`.
- A library may need a version if Compiler Explorer has no `trunk` for it, such as `nanobench@4311`.
- If the `Doxyfile` sets `PROJECT_LOGO`, the logo of every page links to the main page.
- If a repository was given to [`copa_project_version`](@ref copa_project_version), every page links to it from a GitHub
  corner.
- If `head.html` exists in `SOURCE`, its content is added to the `<head>` of every page. It can contain the tags of a
  [social card](https://github.com/jfalcou/copacabana/wiki/Cards-And-Unfurling).

**Example**

A site links to the documentation of another library, `mathlib`, and is written to the directory that the documentation
workflow deploys:

@snippet documentation/CMakeLists.txt doxygen

```sh
cmake --build build --target mylib-doxygen
```

## copa_setup_pch {#copa_setup_pch}

`copa_setup_pch` precompiles headers once for all the test units that include them.

```cmake
copa_setup_pch( TARGET <name> [INTERFACES <target>...] [HEADERS <file>...]
                [PROPERTIES <prop> <value>...] [AUTONOMOUS]
              )
```

**Parameters**

| Name | Default | Effect |
|---|---|---|
| `TARGET` | required | prefix of the target, named `<TARGET>_pch` |
| `INTERFACES` | none | targets linked to `<TARGET>_pch`, whose flags apply to the headers |
| `HEADERS` | none | headers to precompile, relative to the source directory of the project |
| `PROPERTIES` | none | properties and their values, set on the target by `set_target_properties` |
| `AUTONOMOUS` | off | no `main` in the generated source, for headers that define one |

**Creates**

- the target `<TARGET>_pch`, an executable excluded from the default build

**Sets**

- `PROJECT_PCH_TARGET`, set to the target name in the calling scope

**Notes**

- A unit reuses the headers if the target is its argument `PCH`. It must be declared after the target.
- A unit must be compiled with the same flags as the headers, so `INTERFACES` should name the target that units link
  against. If flags differ, Clang stops with an error, while GCC prints a warning and parses the headers again.
- If [`copa_setup_standalone`](@ref copa_setup_standalone) was called earlier, its header is generated before the
  precompilation. That header must be in the source directory, by the argument `DESTINATION`, since `HEADERS` accepts no
  absolute path.

**Example**

Two calls in the `CMakeLists.txt` of a test directory precompile `mylib.hpp` and build every unit with it:

@snippet precompiled-header/test/CMakeLists.txt pch

## copa_setup_precommit_hooks {#copa_setup_precommit_hooks}

`copa_setup_precommit_hooks` adds a target that installs the [pre-commit](https://pre-commit.com) hooks of a project.

```cmake
copa_setup_precommit_hooks( [QUIET] )
```

**Parameters**

| Name | Default | Effect |
|---|---|---|
| `QUIET` | off | no reminder if the hooks are not installed |

**Creates**

- `<project>-setup-hooks`, which runs `pre-commit install` in the source directory of the project

**Requires**

- `pre-commit`. If it is not found, no target is created.
- `.pre-commit-config.yaml` at the root of the repository. If it is missing, the configure prints no message, and the
  installed hook refuses every commit.

**Notes**

- If the hooks are not installed or `pre-commit` is missing, each configure prints a reminder, which gives the command
  to run.
- No reminder is printed if the environment variable `CI` is defined, as it is on a GitHub runner.
- The call has no effect in a source directory without `.git`, such as a release archive, or in a project added by
  another one.
- Hooks are found in a worktree, and in the directory that `core.hooksPath` names. `pre-commit` does not install hooks
  if `core.hooksPath` is set, so they must be installed there by other means.

**Example**

The call takes no argument, and the hooks are installed by one build:

@snippet hooks/CMakeLists.txt hooks

```sh
cmake --build build --target mylib-setup-hooks
```
