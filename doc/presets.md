# Presets {#presets}

Several reusable workflows run CMake and CTest with `--preset`, as do the `config` and `test`
[composite actions](@ref composite-actions). The workflows use fixed preset names. `compile-cost.yml` takes
another through its `preset` input, and `matrix.yml` and `architectures.yml` build the presets that their matrix files
list.

## Workflow presets

| Preset | Kinds | Used by | Requirement |
|---|---|---|---|
| `gcc-sanitize`, `clang-sanitize` | configure, build, test | [`sanitizers.yml`](@ref sanitizers-workflow) | sets the option under which the project calls `copa_setup_sanitizers` with `ENABLE_ASAN` and `ENABLE_UBSAN` |
| `gcc-coverage` | configure, build | [`coverage.yml`](@ref coverage-workflow), and [`documentation.yml`](@ref documentation-workflow) with `coverage: true` | sets the option under which the project calls `copa_setup_coverage`, in `Debug` |
| `clang-compile-cost` | configure, build | [`compile-cost.yml`](@ref compile-cost-workflow), unless its `preset` input gives another | sets the option under which the project calls `copa_setup_compile_cost`, configured like the other CI jobs |
| each preset of a matrix file | configure, build, test | [`matrix.yml`](@ref matrix-workflow), for the file in its `file` input | exists as a test preset unless its row sets `test: false` |
| each preset of a matrix file | configure, and build when present | [`architectures.yml`](@ref architectures-workflow), for the files in its `files` input | for a row without `build-targets`, a build preset of the same name gives the targets. Without one, the row builds the default target |

Each preset must put its binary directory at `build/<preset>`, since `coverage.yml`, `compile-cost.yml`,
`documentation.yml`, and the memcheck steps of `matrix.yml` and the `test` action use that path directly.

Three workflows configure without a preset, pass `-D<PROJECT>_BUILD_TEST=OFF`, and build explicit targets:

| Workflow | Targets |
|---|---|
| `documentation.yml`, except for its coverage report | `<project>-doxygen` |
| [`integration.yml`](@ref integration-workflow) | `install`, then the test projects of `test/integration/` |
| [`package-standalone.yml`](@ref standalone-workflow) | `<project>-standalone` |

## Example

When `compile-cost.yml` measures a project named `mylib`, it uses four presets:

- `clang`, the compiler preset
- `compile-cost`, a hidden preset that sets `MYLIB_COMPILE_COST` to `ON`
- `clang-compile-cost`, the configure preset that inherits from both
- `clang-compile-cost`, the build preset of the same name

```json
{
  "version": 4,
  "configurePresets": [
    {
      "name": "clang",
      "binaryDir": "${sourceDir}/build/${presetName}",
      "generator": "Ninja Multi-Config",
      "cacheVariables": { "CMAKE_CXX_COMPILER": "clang++", "MYLIB_BUILD_TEST": "ON" }
    },
    { "name": "compile-cost", "hidden": true, "cacheVariables": { "MYLIB_COMPILE_COST": "ON" } },
    { "name": "clang-compile-cost", "inherits": ["clang", "compile-cost"] }
  ],
  "buildPresets": [
    { "name": "clang-compile-cost", "configurePreset": "clang-compile-cost" }
  ]
}
```

## Presets of a new project

The template that [`tools/new-project.py`](@ref starting-a-project) copies uses version 4 of the presets format. It
declares 27 configure presets, 7 of them hidden, and 21 build and 21 test presets, with `base-build` and `base-test`
hidden.

`tools/new-project.py` writes the groups or presets given to `--presets`, `native` by default:

| Group | Presets |
|---|---|
| `native` | `gcc`, `clang`, `clang-macos`, `msvc`, `clangcl`, `gcc-sanitize`, `gcc-coverage`, `clang-sanitize`, `clang-coverage`, `clang-compile-cost` |
| `cross` | `gcc-aarch64`, `gcc-aarch64-sve`, `gcc-aarch64-sve2`, `gcc-ppc64`, `wasm`, `rvv128` |
| `cuda` | `nvcc`, `clang-cuda` |
| `intel` | `icpx`, `icpx-sycl` |

Hidden presets are always written, as is every preset that a written preset inherits from.

The hidden configure presets contain the settings that the builds share:

| Hidden preset | Settings | Mixed into |
|---|---|---|
| `base` | binary directory `build/<preset>`, `<PROJECT>_BUILD_TEST=ON`, `CMAKE_CONFIGURATION_TYPES=Debug;Release`, `CMAKE_CXX_SCAN_FOR_MODULES=OFF`, `CMAKE_EXPORT_COMPILE_COMMANDS=ON` | every visible preset |
| `unix-base` | generator `Ninja Multi-Config`, `CMAKE_DEFAULT_BUILD_TYPE=Debug` | every visible preset except `msvc`, `clangcl`, and `nvcc` |
| `windows-base` | generator `Visual Studio 17 2022`, architecture `x64` | `msvc`, `clangcl` |
| `nvidia-base` | generator `Ninja Multi-Config`, `CMAKE_CUDA_COMPILER=nvcc`, `CMAKE_DEFAULT_BUILD_TYPE=Debug` | `nvcc` |
| `sanitize` | `<PROJECT>_ENABLE_SANITIZERS=ON` | `gcc-sanitize`, `clang-sanitize` |
| `coverage` | `<PROJECT>_ENABLE_COVERAGE=ON`, `CMAKE_DEFAULT_BUILD_TYPE=Debug` | `gcc-coverage`, `clang-coverage` |
| `compile-cost` | `<PROJECT>_COMPILE_COST=ON` | `clang-compile-cost` |

The hidden build preset builds [`<project>-test`](@ref test-targets), and the hidden test preset runs the `Debug` tests
and shows the output of any failing test. The workflows override `Debug` with `--build-config`. Every
visible build preset inherits the hidden one, so a matrix row without `build-targets` builds only the tests.

Each visible preset sets its compiler:

| Presets | Compiler |
|---|---|
| `gcc`, `clang`, `clang-macos` | `CMAKE_CXX_COMPILER` in `cacheVariables`, `g++` for `gcc` and `clang++` for the other two. `clang-macos` is `clang` renamed for the macOS matrix files |
| `nvcc` | `nvcc` as the CUDA compiler, from `nvidia-base` |
| `clang-cuda` | `clang++` as the C++ and CUDA compiler in `cacheVariables`, for CUDA architecture `75` |
| `msvc`, `clangcl` | Visual Studio toolset, `ClangCL` for `clangcl` |
| the `cross` and `intel` groups | toolchain file under `test/toolchain/` |

A toolchain file is written only when a selected preset uses it.

The `cross` toolchain files use the compilers and emulators of the `cross-v1` and `wasm-v1`
[images](@ref reusable-workflows), and the `intel` ones those of `sycl-v1`. Any image with the same toolchains works.

The `cross` toolchain files set `CMAKE_CROSSCOMPILING_CMD` to QEMU for the ARM and PowerPC presets, to `run_wasm.sh`
for `wasm`, and to `run_rvv128.sh` for `rvv128`. Both scripts are written with their
toolchain file, in the same directory.

## Notes

A workflow preset must use the same toolchain, instruction set, flags, and defines as the other CI jobs.

A `sanitizers.yml`, `coverage.yml`, or `compile-cost.yml` preset that sets only the compiler leaves `CMAKE_CXX_FLAGS`
empty, and builds without the flags and defines that the matrix rows pass.
