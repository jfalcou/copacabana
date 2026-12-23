Tutorial {#tutorial}
========

# Writing the tutorial {#tutorial-writing}

- Show the first use of **SAMPLE**, in the order a newcomer learns its types and functions, once the library is
  [installed](@ref setup).
- Begin with the problem the library solves, then give the shortest program that solves it.
- Give each step a section named after its subject, with the anchor `{#tutorial-<subject>}`. A step section has:
  - a lead that names what the example builds.
  - the example, which a reader copies and runs as it is.
  - a `@warning`, when the step has a pitfall.
- Take each example from a `test/doc` source file with `@godbolt{doc/<file>.cpp,snippet}`, which shows the lines
  between two `//! [snippet]` lines. Each `test/doc` source file is a test unit, so an API change that an example
  does not follow breaks the test build.
- Link each entity at its first use to its group, as `[sample::version](@ref %sample_version)`.
- Explain a surprising result by contrast with the expected result.
- Split a long tutorial into a page per subject, each listed under Getting Started in `doc/layout.xml`.
- Remove these guidelines once the page has its content.

# Library version {#tutorial-version}

A program reads the version of **SAMPLE** from [sample::version](@ref sample_version):

@godbolt{doc/version.cpp,snippet}
