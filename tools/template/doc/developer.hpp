//======================================================================================================================
/*
  SAMPLE - @brief@
  Copyright : SAMPLE Project Contributors
  SPDX-License-Identifier: BSL-1.0
*/
//======================================================================================================================

//! @defgroup sample_extension Extension Points
//! @brief Entities that a contributor or a library built on **SAMPLE** uses
//!
//! A Developer Documentation group covers one subject beyond the user-level API, for a contributor or for the author of
//! a library built on **SAMPLE**. It is defined in `doc/developer.hpp`, and has a line under Developer Documentation in
//! `doc/layout.xml`, as a User Documentation group does. Its subjects are:
//!
//! - the customization points, and the traits a developer specializes for a type to work with the library.
//! - the build configuration macros.
//! - the internal architecture, a page per component, when a contributor needs it.
//!
//! A group here documents an entity that a developer calls or specializes, and never the implementation behind it.
//! `copa_setup_doxygen`, in `CMakeLists.txt`, hides an implementation declared in a namespace named in its
//! `HIDDEN_NAMESPACES`, which is `_` by default. Remove this group, its file, and its line in `doc/layout.xml` when
//! the library has no such subject.
