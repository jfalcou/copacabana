//======================================================================================================================
//  Copacabana - Common CMake Package Tools
//  Copyright : Copacabana Project Contributors
//  SPDX-License-Identifier: BSL-1.0
//======================================================================================================================
//! [box]
// build error: box requires an arithmetic type

#include <type_traits>

template<typename T> struct box
{
  static_assert(std::is_arithmetic_v<T>, "box requires an arithmetic type");
  T value;
};

int main() { box<void*> b{}; }
//! [box]
