# Documentation and tooling {#documentation-and-tooling}

`copa_setup_doxygen`, `copa_setup_pch`, and `copa_setup_precommit_hooks` add a Doxygen site, a precompiled header for
the test units, and a target that installs the git hooks.

## copa_setup_doxygen {#copa_setup_doxygen}

`copa_setup_doxygen` adds a target that builds a Doxygen site, styled by
[doxygen-awesome-css](https://github.com/jothepro/doxygen-awesome-css).

```cmake
copa_setup_doxygen( [SOURCE <dir>] [DESTINATION <dir>] [TARGET <name>]
                    [TAGFILES <name>=<url>...] [HIDDEN_NAMESPACES <name>...]
                    [GODBOLT_LIBRARIES <lib>...] [GODBOLT_COMPILER <id>] [GODBOLT_OPTIONS <flags>]
                    [COLOR_HUE <n>] [COLOR_SATURATION <n>] [COLOR_LIGHTNESS <n>] [COLOR_GAMMA <n>]
                    [QUIET]
                  )
```

**Parameters**

| Name | Default | Effect |
|---|---|---|
| `SOURCE` | `<source>/doc` | directory of the `Doxyfile`, where Doxygen runs |
| `DESTINATION` | `<build>/docs` | directory for the generated pages |
| `TARGET` | `<project>-doxygen` | target name |
| `TAGFILES` | none | other Doxygen sites to link to, each given as `<name>=<url>` |
| `HIDDEN_NAMESPACES` | `_` | names of the implementation namespaces, hidden from the site and shown as implementation defined in a signature |
| `GODBOLT_LIBRARIES` | none | libraries loaded by Compiler Explorer, at `trunk` unless a version follows an `@` |
| `GODBOLT_COMPILER` | `clang1600` | Compiler Explorer identifier of the compiler |
| `GODBOLT_OPTIONS` | `-O3 -std=c++20 -DNDEBUG` | options passed to that compiler |
| `COLOR_HUE` | `220` | theme hue, in degrees |
| `COLOR_SATURATION` | `39` | theme saturation, as a percentage |
| `COLOR_LIGHTNESS` | `45` | theme lightness, as a percentage |
| `COLOR_GAMMA` | `80` | Doxygen's `HTML_COLORSTYLE_GAMMA` |
| `QUIET` | off | no status message |

**Creates**

- the target, which runs Doxygen on `<SOURCE>/Doxyfile`
- in `DESTINATION`, next to the pages:
  - `<project>.tag`, a tag file that other projects can pass to `TAGFILES`
  - `compile-cost.html`, which displays a measurement taken by [`copa_setup_compile_cost`](@ref copa_setup_compile_cost)
  - `doxygen-awesome.LICENSE.txt` and `highlight.LICENSE.txt`, the license texts of doxygen-awesome and highlight.js

**Sets**

- `PROJECT_DOXYGEN_SOURCE_DIR` and `PROJECT_DOXYGEN_OUTPUT_DIR` in the calling scope, from `SOURCE` and `DESTINATION`

**Requires**

- Doxygen. If it is not found, no target is created, and a status message is printed.
- `python3`, which runs the input filter that the shared settings declare
- network access the first time the project is configured, to download doxygen-awesome-css 2.4.2 and highlight.js
  11.12.0
- a `Doxyfile` that includes the shared settings. If it is missing, the target fails.

  @snippet mylib/doc/Doxyfile doxyfile

**Notes**

- If the [documentation workflow](@ref documentation-workflow) deploys a site, `TARGET` must keep its default value and
  `DESTINATION` must be `${PROJECT_BINARY_DIR}/doc`.
- A project can change one of the [shared settings](@ref doxyfile) only after the `@INCLUDE` line.
- The main page of a site is a Markdown file listed in `INPUT` that starts with `@mainpage` and a title. Without one,
  the main page is empty.
- At configure time, the function downloads `<url>/<name>.tag` for each entry of `TAGFILES`. If a download fails, it
  prints a warning and uses the copy from an earlier run, if there is one.
- Symbols from `TAGFILES` sites can be linked to, but are removed from the site's search results.
- A block that defines `main` is run on Compiler Explorer when the page loads, and its output is displayed below it. A
  button opens it in Compiler Explorer.
- [highlight.js](https://highlightjs.org) highlights the CMake, shell, YAML, and JSON blocks. It takes the language
  from the fence or from `@code`, or from the file name in `@snippet` and `@include`.
- A library without a `trunk` on Compiler Explorer needs a version, such as `nanobench@4311`.
- If the `Doxyfile` sets `PROJECT_LOGO`, every page's logo links to the main page.
- If the `Doxyfile` sets `PROJECT_ICON`, Doxygen copies the file into the site, and every page names it as its icon.
- The site follows the color scheme of the system. In dark mode, its colors keep `COLOR_HUE` and `COLOR_SATURATION`,
  at the lightnesses 45, 65, and 80 percent, whatever `COLOR_LIGHTNESS`.
- If a repository was given to [`copa_project_version`](@ref copa_project_version), every page links to it from a GitHub
  corner.
- If `head.html` exists in `SOURCE`, its content is added to the `<head>` of every page. It can contain
  [social card](@ref cards-and-unfurling) tags.

**Example**

The site of `mylib` links to the documentation of `mathlib` and is written to the directory that the documentation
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
| `HEADERS` | none | headers to precompile, relative to the project source directory |
| `PROPERTIES` | none | properties and their values, set on the target with `set_target_properties` |
| `AUTONOMOUS` | off | no `main` in the generated source, for headers that define one |

**Creates**

- the target `<TARGET>_pch`, an executable excluded from the default build

**Sets**

- `PROJECT_PCH_TARGET`, set to the target name in the calling scope

**Notes**

- A unit reuses the headers if its `PCH` argument is the target. The unit must be declared after the target.
- A unit must be compiled with the same flags as the headers, so `INTERFACES` should list the target that units link
  against. If flags differ, Clang stops with an error, while GCC prints a warning and parses the headers again.
- If [`copa_setup_standalone`](@ref copa_setup_standalone) was called earlier, its header is generated before the
  headers are precompiled. Write that header into the source directory with `DESTINATION`, since `HEADERS` accepts no
  absolute path.

**Example**

Two calls in a test directory's `CMakeLists.txt` precompile `mylib.hpp` and build every unit with it:

@snippet precompiled-header/test/CMakeLists.txt pch

## copa_setup_precommit_hooks {#copa_setup_precommit_hooks}

`copa_setup_precommit_hooks` adds a target that installs a project's [pre-commit](https://pre-commit.com) hooks.

```cmake
copa_setup_precommit_hooks( [QUIET] )
```

**Parameters**

| Name | Default | Effect |
|---|---|---|
| `QUIET` | off | no reminder if the hooks are not installed |

**Creates**

- `<project>-setup-hooks`, which runs `pre-commit install` in the project source directory

**Requires**

- `pre-commit`. If it is not found, no target is created.
- `.pre-commit-config.yaml` at the repository root. If it is missing, the configure step prints no message, and the installed
  hook rejects every commit.

**Notes**

- If the hooks are not installed or `pre-commit` is missing, every configure prints a reminder with the
  command to run.
- No reminder is printed if the environment variable `CI` is defined, as it is on a GitHub runner.
- The call has no effect in a source directory without `.git`, such as a release archive, or in a subproject.
- The function finds the hooks in a worktree and in the `core.hooksPath` directory. `pre-commit` does not install hooks
  while `core.hooksPath` is set: install them in that directory another way.

**Example**

The call takes no argument. Building the target once installs the hooks:

@snippet hooks/CMakeLists.txt hooks

```sh
cmake --build build --target mylib-setup-hooks
```
