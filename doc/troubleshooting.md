# Troubleshooting {#troubleshooting}

A failure in a **COPACABANA** project is often reported by a step other than the one that failed.

## Hooks that never run on a commit

The hook `.git/hooks/pre-commit` is local to each clone.
[`copa_setup_precommit_hooks`](@ref copa_setup_precommit_hooks) does not install it. In a clone outside CI, the
function prints a banner at configure time when [pre-commit](https://pre-commit.com/) or the hook is missing, and the
rest of the CMake output can hide that banner.

Install pre-commit, then install the hook once in the clone with `pre-commit install`. Once pre-commit is installed,
a newly configured build tree also has the target `<project>-setup-hooks`, which runs `pre-commit install` when built
with `cmake --build build --target <project>-setup-hooks`. Commits made before the hook was installed are often
unformatted, and CI rejects them. Run `pre-commit run --all-files` once and commit the result.

`pre-commit install` refuses to run while `core.hooksPath` is set, in the clone or globally. Unset it first with
`git config --unset core.hooksPath`, adding `--global` for the global setting.

## Green pull request that cannot be merged {#troubleshooting-ruleset}

A required check refers to a job that no longer exists. Renaming a job, or calling it through a reusable workflow under
another `name:`, changes the context that the ruleset requires, and GitHub then waits for the old context while all the
checks are green. A new **COPACABANA** pin can also rename a job inside a reusable workflow, and that job name is the
second half of the context.

The pull request's checks list the old context as `Expected`, with no status. In the repository
settings, replace it in the
[ruleset](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository)
of `main` with the context that the job now reports.

The ruleset of a [new project](@ref starting-a-project) requires `Meta Checks / Pre-commit` among other contexts. The
[pre-commit checks](@ref precommit-workflow) report it.

## COPACABANA pins on two commits

A project has two **COPACABANA** pins: the `uses:` lines in the workflows, and the `GIT_TAG` of
`CPMAddPackage(NAME COPACABANA ...)` in `cmake/dependencies.cmake`. Dependabot updates neither: a new project's
settings ignore `jfalcou/*` in `uses:` lines, and no Dependabot ecosystem reads `CPMAddPackage`. When the pins differ,
the workflows of one version call the CMake functions of another.

Move both pins to the same commit in one pull request.

## `Requires a newer version of COPACABANA (8) than currently included (0)`

CPM gives the version 0 to a package fetched by a SHA without a `VERSION`, and keeps the first declaration of a name.
A dependency that declares **COPACABANA** by a tag, such as `GIT_TAG v8`, then asks for a newer version than the one
of the project. Declare the last release beside the SHA in `cmake/dependencies.cmake`:

```cmake
CPMAddPackage(NAME COPACABANA GITHUB_REPOSITORY jfalcou/copacabana VERSION 10.1.0 GIT_TAG <sha>)
```

## `pip: not found`, `python3: No module named pip`

The compiler images have no pip. Install a Python tool with `actions/setup-python` in a job without a container, as
[`precommit.yml`](@ref precommit-workflow) does, or use a tool the image already has.

## Integration run testing a dependency's suite

`FetchContent_MakeAvailable(dep)` adds every target of the dependency, with its tests, and takes no options. Set the
dependency's test option in the cache before the call, as in `set(DEP_BUILD_TEST OFF CACHE BOOL "" FORCE)` for an option
that defaults to `ON`, or fetch the dependency with `CPMAddPackage` and its `OPTIONS`.

## Doxygen job reporting that the run did not happen

Doxygen parsed fewer files than the `min-parsed-files` input of the
[documentation workflow](@ref documentation-workflow) requires, ten by default. Fix `INPUT` in the
`Doxyfile` when it no longer points to the sources. If the project has fewer files, set `min-parsed-files` to the number
of files it has. The check exists because a Doxygen run that reads nothing reports zero warnings.

## `gcovr` unable to infer a working directory

`gcov` and the compiler that wrote the notes differ in major version: `gcov-14` reads nothing written by g++ 15, and
under clang, `llvm-cov` has to match the compiler in the same way. [`copa_setup_coverage`](@ref copa_setup_coverage)
checks the pair against the configured compiler and gives the package to install in its error. After a successful
configure, this error means that another compiler wrote the notes.

## Coverage job failing on `No line was measured.`

The [`copa_setup_coverage`](@ref copa_setup_coverage) report counted no line under its `FILTER`, `include/<prefix>/` by
default. Either the project's headers are in another directory, or no unit that the report runs includes them. Set
`FILTER` to the header directory, or include the headers from a unit.

## Compile cost without a delta

The summary starts with `No reference from main was found, so this run has no delta.` There
is no [reference](@ref compile-cost-workflow) artifact for `main`: the first merge has not happened yet, or the
artifact has expired. The next push to `main` records it.

## Standalone job failing at `git checkout standalone`

The branch does not exist. [`package-standalone.yml`](@ref standalone-workflow) commits to it but does not create it.
Push an empty `standalone` branch once, as in the [first steps](@ref starting-a-project) of a project.

## Scaffolded `ci.yml` that never starts

A `needs:` lists a job that the file does not declare, and GitHub rejects the file before any job runs, with a run of
zero jobs and no log. `tools/new-project.py` removes these names itself. When removing a job by hand, remove its name
from every `needs:` list too.

## No GitHub corner on the pages

[`copa_project_version`](@ref copa_project_version) received no `REPOSITORY`. Without it, the repository's owner is
unknown and the pages have no GitHub corner.

## Doxygen commands ignored without an error

Doxygen reports an unknown command as a warning, never as an error, and renders the page without it: `@agmtogroup`
instead of `@addtogroup` leaves the headers without a group. These warnings appear in the warning count that
`documentation.yml` reports on each pull request. The count covers every line of the log, including the configuration
warnings, which have no file name.

## Half a comment missing from the page

An unclosed backtick or code block swallows the rest of its comment, and a group declared inside itself swallows its
content. Neither fails the build: they only shorten the page, and the warning count above includes them.

## Godbolt button pointing to the wrong code

`@godbolt` includes an example, which must exist. `@godbolt_todo` takes the same path to an example not yet written and
renders only its name. The libraries, the compiler, and the options that the button sends to Compiler Explorer come from
the `GODBOLT_LIBRARIES`, `GODBOLT_COMPILER`, and `GODBOLT_OPTIONS` arguments of the
[`copa_setup_doxygen`](@ref copa_setup_doxygen) call. A `Doxyfile` copied from another project without the shared
settings keeps that project's libraries and `PREDEFINED` guard. A custom HTML header copied from that project also
keeps them.

A value copied with a typo produces no warning: `-DNEDBUG` in `GODBOLT_OPTIONS` defines the macro `NEDBUG` and leaves
`NDEBUG` undefined.

## Dependency missing at the first configure of a clone {#troubleshooting-dependency}

A `CPMAddPackage` call in `cmake/dependencies.cmake` that is guarded by a project option never runs on a new build tree.
That file is read before `copa_add_option` declares the options, so the option is undefined and the guard is false. The
second configure succeeds because the option is then in the cache. A preset hides the error, because its
`cacheVariables` are set before `CMakeLists.txt` is read.

Declare the package in `cmake/dependencies.cmake`, then fetch it after the options with `<project>_get_package`, as in
[dependencies and options](@ref project-anatomy-options).
