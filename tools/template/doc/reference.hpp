//======================================================================================================================
/*
  SPDX-FileCopyrightText: SAMPLE Project Contributors
  SPDX-License-Identifier: BSL-1.0
*/
//======================================================================================================================

//! @defgroup sample_intervals Intervals
//! @brief Closed intervals of ordered values, and the functions on them
//!
//! A User Documentation group covers a subject of the user-level API. The `sample_intervals` group
//! is declared in `doc/reference.hpp` by two lines:
//!
//! - `//! @defgroup %sample_intervals Intervals`
//! - `//! @brief Closed intervals of ordered values, and the functions on them`
//!
//! The site lists every group, and the entities in each, under Reference API.
//!
//! Each function, variable, alias, or macro of the subject has its own group inside the subject
//! group. That group's id and title are:
//!
//! - `sample_<name>` and `<name>`, for an entity of the namespace `sample`.
//! - `sample_<namespace>_<name>` and `<namespace>::<name>`, for an entity of a nested namespace.
//!
//! The `sample::clamp` group is defined in `doc/reference.hpp` by three lines:
//!
//! - `//! @defgroup %sample_clamp clamp`
//! - `//! @ingroup %sample_intervals`
//! - `//! @brief Clamps a value to an interval`
//!
//! The entry, in the header that declares the entity, begins with `//! @ingroup %sample_clamp` and
//! gives:
//!
//! - the header file.
//! - the parameters.
//! - the return value, with its edge cases.
//! - an example, a `@godbolt` of a `test/doc` source file and its `snippet` tag.
//! - the related entities, in `@see`.
//!
//! Each part has its Doxygen command, as in the sample::clamp entry of `include/sample/sample.hpp`.
//!
//! A class has its own page, named after it, and its entry begins with `//! @ingroup
//! %sample_intervals`. In a class entry, each member has a comment, and a member function has `@param`
//! and `@return`, as in the sample::interval entry.
//!
//! A concept has its own page too, which the site lists under Concepts. Its entry has no
//! `@ingroup`, and lists the operations that a model supports, as the sample::ordered entry does.
//!
//! A new group's description states its subject and is written in place of these guidelines.

//! @defgroup sample_clamp clamp
//! @ingroup sample_intervals
//! @brief Clamps a value to an interval

//! @defgroup sample_configuration Configuration
//! @brief Values that describe the library build

//! @defgroup sample_version version
//! @ingroup sample_configuration
//! @brief The library's major and minor version numbers

//! @defgroup sample_codename codename
//! @ingroup sample_configuration
//! @brief The library release name
