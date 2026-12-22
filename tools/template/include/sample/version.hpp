//======================================================================================================================
/*
  SPDX-FileCopyrightText: SAMPLE Project Contributors
  SPDX-License-Identifier: BSL-1.0
*/
//======================================================================================================================
#pragma once

#include <compare>

namespace sample
{
  //! @ingroup sample_configuration
  //! @brief Library version number
  //!
  //! Two versions compare by their major numbers, then by their minor numbers. A version is an
  //! aggregate, built as `{major, minor}`.
  //!
  //! @groupheader{Header file}
  //!
  //! @code
  //! #include <sample/version.hpp>
  //! @endcode
  //!
  //! @groupheader{Example}
  //! @godbolt{doc/version.cpp,snippet}
  struct version_type
  {
    //! The major number
    int                   major;

    //! The minor number
    int                   minor;

    //! @brief Compares two versions, the major numbers first
    friend constexpr auto operator<=>(version_type, version_type) = default;
  };

  //! @ingroup sample_version
  //! The library version that this header belongs to.
  inline constexpr version_type version {0, 1};

  //! @ingroup sample_codename
  //! The name of the release this header was built from, empty before the first release.
  inline constexpr char const*  codename = "";
}
