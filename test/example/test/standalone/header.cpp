//======================================================================================================================
//  Copacabana - Common CMake Package Tools
//  Copyright : Copacabana Project Contributors
//  SPDX-License-Identifier: BSL-1.0
//======================================================================================================================
#include <example.hpp>

int main()
{
  example::type<int> stored = {};
  stored.data.push_back(example::clamp_to_value(2000));

  return !(stored.data.front() == example::value<int> && example::version == "1.0.1");
}
