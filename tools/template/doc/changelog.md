Changelog {#changelog}
=========

# Writing the changelog {#changelog-writing}

- Under Upcoming version, each pull request adds one entry, in the imperative, to each section its change falls under.
- An entry ends with a link to its pull request, once the pull request exists, as in
  `Add sample::midpoint ([#12](<repository URL>/pull/12))`.
- A version has five sections, in this order, and leaves out a section without entries:
  - Breaking Changes: a change that makes a project edit its code or its build. The entry gives the new form, as in
    `Rename sample::lerp to sample::mix`.
  - Features: a new entity, option, or behavior, as in `Add sample::midpoint`. A pull request that adds an entity
    and its reference page adds no line under Documentation.
  - Fixes: a corrected defect. The entry states the correct behavior, as in
    `Return a NaN from sample::midpoint on an empty interval`.
  - Compile Time: a change in the compilation time or memory of a project that includes the library, as in
    `Reduce the instantiations of sample::clamp`.
  - Documentation: a page added or rewritten, as in `Add a tutorial on intervals`.
- An entry states the change alone, without the old behavior or a measure. A change to the CI, the README, or the
  tests has no entry.
- A release renames Upcoming version as `Version X.Y.Z - <name>`. `X.Y.Z` is the number set by `copa_project_version` in
  `CMakeLists.txt`, and sample::version contains `X` and `Y`. `<name>` is the release name the maintainers choose, which
  sample::codename contains. The next pull request opens a new Upcoming version above it.
- Remove these guidelines once the changelog has its first version section.

# Upcoming version

## Features

  * Add sample::clamp, sample::interval, and sample::ordered
