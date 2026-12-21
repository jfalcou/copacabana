//======================================================================================================================
/*
  SAMPLE - @brief@
  Copyright : SAMPLE Project Contributors
  SPDX-License-Identifier: BSL-1.0
*/
//======================================================================================================================

//! @defgroup sample_configuration Configuration
//! @brief Values that describe the library build
//!
//! A User Documentation group covers a subject of the user-level API, and takes two lines:
//!
//! - `//! @defgroup %sample_configuration Configuration` in `doc/reference.hpp`, followed by its `//! @brief`.
//! - `<tab type="user" url="@ref %sample_configuration" title="Configuration"/>` under User Documentation in
//!   `doc/layout.xml`.
//!
//! Each entity of the subject has its own group inside the subject group, with the id `sample_<name>` and its qualified
//! name as title. A group URL comes from the group id, and stays the same when the entity signature changes. The
//! `sample::version` group is defined in `doc/reference.hpp` by three lines:
//!
//! - `//! @defgroup %sample_version sample::version`
//! - `//! @ingroup %sample_configuration`
//! - `//! @brief The library version, as major.minor.patch`
//!
//! The entry, in the header that declares the entity, begins with `//! @ingroup %sample_version`.
//!
//! Write a new group's subject in its description.

//! @defgroup sample_version sample::version
//! @ingroup sample_configuration
//! @brief The library version, as major.minor.patch
