//======================================================================================================================
/*
  SAMPLE - @brief@
  Copyright : SAMPLE Project Contributors
  SPDX-License-Identifier: BSL-1.0
*/
//======================================================================================================================
#pragma once

#include <concepts>
#include <string_view>

//! @brief Root namespace for SAMPLE
namespace sample
{
  //! @ingroup sample_version
  //! The version this header was built from, as `major.minor.patch`.
  inline constexpr std::string_view version = "0.1.0";

  //! @brief A type whose values are totally ordered
  //!
  //! A type `T` models sample::ordered when it models
  //! [std::totally_ordered](https://en.cppreference.com/w/cpp/concepts/totally_ordered): `<`, `<=`,
  //! `>`, `>=`, `==`, and `!=` compare two values of `T` consistently. A floating-point NaN lies
  //! outside that order.
  //!
  //! @groupheader{Header file}
  //!
  //! @code
  //! #include <sample/sample.hpp>
  //! @endcode
  //!
  //! @groupheader{Example}
  //! @godbolt{doc/ordered.cpp,ordered}
  template<typename T>
  concept ordered = std::totally_ordered<T>;

  //! @ingroup sample_intervals
  //! @brief A closed interval of ordered values
  //!
  //! sample::interval is an aggregate, built as `{lower, upper}`. Its bounds are never swapped, and
  //! an interval whose lower bound is greater than its upper bound contains no value.
  //!
  //! @tparam T Type of the bounds, a model of sample::ordered.
  //!
  //! @groupheader{Header file}
  //!
  //! @code
  //! #include <sample/sample.hpp>
  //! @endcode
  //!
  //! @groupheader{Example}
  //! @godbolt{doc/interval.cpp,interval}
  template<ordered T> struct interval
  {
    //! The lower bound
    T              lower;

    //! The upper bound
    T              upper;

    //! @brief Tests whether a value belongs to the interval
    //!
    //! @param x Value to test.
    //! @return `true` if `lower <= x` and `x <= upper`, and `false` otherwise.
    constexpr bool contains(T x) const noexcept { return lower <= x && x <= upper; }
  };

  //! @ingroup sample_clamp
  //!
  //! @groupheader{Header file}
  //!
  //! @code
  //! #include <sample/sample.hpp>
  //! @endcode
  //!
  //! **Parameters**
  //!
  //! * `x`: Value to clamp. Its type is the bound type of `i`, without conversion.
  //! * `i`: Interval to clamp `x` into.
  //!
  //! **Return value**
  //!
  //! `i.lower` if `x < i.lower`, `i.upper` if `i.upper < x`, and `x` otherwise. On an interval that
  //! contains no value, the result is `i.lower` if `x < i.lower`, and `i.upper` otherwise.
  //!
  //! @groupheader{Example}
  //! @godbolt{doc/clamp.cpp,clamp}
  //!
  //! @see sample::interval
  template<ordered T> constexpr T clamp(T x, interval<T> const& i) noexcept
  {
    return x < i.lower ? i.lower : (i.upper < x ? i.upper : x);
  }
}
