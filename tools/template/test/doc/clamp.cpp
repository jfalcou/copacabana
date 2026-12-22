//======================================================================================================================
/*
  SPDX-FileCopyrightText: SAMPLE Project Contributors
  SPDX-License-Identifier: BSL-1.0
*/
//======================================================================================================================
//! [snippet]
#include <sample/sample.hpp>

#include <iostream>

int main()
{
  sample::interval<int> digits {0, 9};

  std::cout << sample::clamp(-3, digits) << "\n";
  std::cout << sample::clamp(5, digits) << "\n";
  std::cout << sample::clamp(42, digits) << "\n";
}
//! [snippet]
