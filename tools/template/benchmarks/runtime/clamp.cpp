//======================================================================================================================
/*
  SPDX-FileCopyrightText: SAMPLE Project Contributors
  SPDX-License-Identifier: BSL-1.0
*/
//======================================================================================================================
#define TTS_MAIN
#include <sample/sample.hpp>
#include <tts/benchmarks.hpp>

#include <algorithm>

TTS_CASE("sample::clamp returns what std::clamp returns")
{
  auto x           = tts::bench::random<double>(-100., 100.);

  auto with_std    = [](double v) { return std::clamp(v, -1., 1.); };
  auto with_sample = [](double v) { return sample::clamp(v, sample::interval<double> {-1., 1.}); };

  tts::bench::benchmark b("clamp");
  TTS_REGISTER_BENCHMARK(b, double, "std::clamp", with_std, x);
  TTS_REGISTER_BENCHMARK(b, double, "sample::clamp", with_sample, x);
  b.run();

  for(std::size_t i = 0; i < x.size(); ++i) TTS_EQUAL(with_sample(x[ i ]), with_std(x[ i ]));
};
