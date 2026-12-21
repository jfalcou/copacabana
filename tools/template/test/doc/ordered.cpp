//======================================================================================================================
/*
  SAMPLE - @brief@
  Copyright : SAMPLE Project Contributors
  SPDX-License-Identifier: BSL-1.0
*/
//======================================================================================================================
//! [ordered]
#include <sample/sample.hpp>

#include <iostream>
#include <string>

struct opaque
{
};

int main()
{
  std::cout << std::boolalpha;
  std::cout << "int:         " << sample::ordered<int> << "\n";
  std::cout << "std::string: " << sample::ordered<std::string> << "\n";
  std::cout << "opaque:      " << sample::ordered<opaque> << "\n";
}
//! [ordered]
