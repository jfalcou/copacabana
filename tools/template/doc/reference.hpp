//======================================================================================================================
/*
  SAMPLE - @brief@
  Copyright : SAMPLE Project Contributors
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
//! A group URL comes from the group id, and stays the same when the entity signature changes.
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
//! - an example, a `@godbolt` of a `test/doc` source file and its tag.
//! - the related entities, in `@see`.
//!
//! The sample::clamp entry in `include/sample/sample.hpp` gives the commands of each part.
//!
//! A class has its own page, named after it, and its entry begins with `//! @ingroup
//! %sample_intervals`. The sample::interval entry has a comment on each member, with `@param` and
//! `@return` on a member function.
//!
//! A concept has its own page too, which the site lists under Concepts. Its entry has no
//! `@ingroup`, and lists the operations that a model supports, as the sample::ordered entry does.
//!
//! A new group's description states its subject, and this group's description replaces these
//! guidelines.

//! @defgroup sample_clamp clamp
//! @ingroup sample_intervals
//! @brief Clamps a value to an interval

//! @defgroup sample_configuration Configuration
//! @brief Values that describe the library build

//! @defgroup sample_version version
//! @ingroup sample_configuration
//! @brief The library version, as major.minor.patch
