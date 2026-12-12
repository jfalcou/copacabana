//======================================================================================================================
//  Copacabana - Common CMake Package Tools
//  Copyright : Copacabana Project Contributors
//  SPDX-License-Identifier: BSL-1.0
//======================================================================================================================
#include <cstdio>

#if defined(SAMPLE_UNLINK)
int missing();
#endif

int main()
{
#if defined(SAMPLE_BREAK)
  int answer = missing;
#elif defined(SAMPLE_UNLINK)
  int answer = missing();
#else
  int answer = 42;
#endif

#if defined(SAMPLE_LEAK)
  int* lost = new int[4];
  std::printf("%p\n", static_cast<void*>(lost));
#endif

#if defined(SAMPLE_FAIL)
  std::puts("the answer is 41");
  return 1;
#else
  return answer == 42 ? 0 : 1;
#endif
}
