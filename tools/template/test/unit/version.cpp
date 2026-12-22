//======================================================================================================================
/*
  SPDX-FileCopyrightText: SAMPLE Project Contributors
  SPDX-License-Identifier: BSL-1.0
*/
//======================================================================================================================
#include <sample/sample.hpp>

#include <iostream>

static_assert(sample::version_type {0, 9} < sample::version_type {1, 0});
static_assert(sample::version_type {1, 2} == sample::version_type {1, 2});
static_assert(sample::version >= sample::version_type {0, 1});

int main()
{
  std::cout << "sample " << sample::version.major << '.' << sample::version.minor << "\n";
}
