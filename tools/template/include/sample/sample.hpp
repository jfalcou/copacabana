//======================================================================================================================
/*
  SAMPLE - @brief@
  Copyright : SAMPLE Project Contributors
  SPDX-License-Identifier: BSL-1.0
*/
//======================================================================================================================
#pragma once

#include <string_view>

//! @brief Root namespace for SAMPLE
namespace sample
{
  //! @ingroup sample_version
  //! The version this header was built from, as `major.minor.patch`.
  inline constexpr std::string_view version = "0.1.0";
}
