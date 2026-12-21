//======================================================================================================================
/*
  SAMPLE - @brief@
  Copyright : SAMPLE Project Contributors
  SPDX-License-Identifier: BSL-1.0
*/
//======================================================================================================================
//! [interval]
#include <sample/sample.hpp>

#include <iostream>

int main()
{
  sample::interval<double> unit {0.0, 1.0};

  std::cout << std::boolalpha;
  std::cout << unit.contains(0.5) << "\n";
  std::cout << unit.contains(1.5) << "\n";
}
//! [interval]
