//======================================================================================================================
/*
  SPDX-FileCopyrightText: SAMPLE Project Contributors
  SPDX-License-Identifier: BSL-1.0
*/
//======================================================================================================================
#include <sample/sample.hpp>

#include <cstdint>

template<typename T> T clamp_unit(T x)
{
  return sample::clamp(x, sample::interval<T> {T {0}, T {1}});
}

int main()
{
  auto integers = clamp_unit<std::int8_t>(1) + clamp_unit<std::int16_t>(1) +
                  clamp_unit<std::int32_t>(1) + clamp_unit<std::int64_t>(1) +
                  clamp_unit<std::uint8_t>(1) + clamp_unit<std::uint16_t>(1) +
                  clamp_unit<std::uint32_t>(1) + clamp_unit<std::uint64_t>(1);
  auto reals    = clamp_unit<float>(1.f) + clamp_unit<double>(1.);
  return integers == 8 && reals == 2. ? 0 : 1;
}
