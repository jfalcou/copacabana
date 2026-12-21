//======================================================================================================================
/*
  SAMPLE - @brief@
  Copyright : SAMPLE Project Contributors
  SPDX-License-Identifier: BSL-1.0
*/
//======================================================================================================================
#include <sample/sample.hpp>

#include <string>

struct opaque
{
};

static_assert(sample::ordered<int> && sample::ordered<std::string> && !sample::ordered<opaque>);

constexpr sample::interval<int> digits {0, 9};
constexpr sample::interval<int> empty {9, 0};

static_assert(digits.contains(0) && digits.contains(9) && !digits.contains(10));
static_assert(!empty.contains(5));
static_assert(sample::clamp(-3, digits) == 0 && sample::clamp(5, digits) == 5 &&
              sample::clamp(42, digits) == 9);
static_assert(sample::clamp(-3, empty) == 9 && sample::clamp(5, empty) == 9 &&
              sample::clamp(42, empty) == 0);

int main() { return sample::clamp(42, digits) == 9 ? 0 : 1; }
