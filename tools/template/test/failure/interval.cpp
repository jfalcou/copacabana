//======================================================================================================================
/*
  SPDX-FileCopyrightText: SAMPLE Project Contributors
  SPDX-License-Identifier: BSL-1.0
*/
//======================================================================================================================
#include <sample/sample.hpp>

// build error-gcc: template constraint failure for
// build error-clang: constraints not satisfied for class template 'interval'

struct point
{
  int x;
  int y;
};

int main()
{
  point                   origin {0, 0};
  sample::interval<point> box {origin, origin};
  return box.lower.x;
}
