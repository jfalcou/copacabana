# Compile cost {#compile-cost}

`copa_setup_compile_cost` measures what each translation unit costs to compile. `copa_setup_time_trace` measures
where that cost goes.

Both add a Clang flag to an `INTERFACE` target, given as their first argument (every target linking against that
interface target is measured, and no other).

If the compiler is not Clang, both stop the configure step (GCC provides neither `-fproc-stat-report` nor
`-ftime-trace`).

`copa_setup_heavy_pool` restricts the heaviest measured units to a Ninja pool.

## copa_setup_compile_cost {#copa_setup_compile_cost}

`copa_setup_compile_cost` records the peak memory and the CPU time of each compilation and each link of the measured
units, and adds the targets that measure and report.

```cmake
copa_setup_compile_cost( <target> [PREFIX <name>] [DEPENDS <target>] [BASELINE <csv>] [EXCLUDE <regex>] )
```

**Parameters**

| Name | Default | Effect |
|---|---|---|
| `<target>` | required | interface target to which the flag is added |
| `PREFIX` | the project name in lowercase | prefix of the generated targets, also used by the default of `DEPENDS` |
| `DEPENDS` | `<prefix>-test` | the target that builds the units to measure |
| `BASELINE` | `COPA_COMPILE_COST_BASELINE`, else none | an earlier CSV, for a delta column |
| `EXCLUDE` | `COPA_COMPILE_COST_EXCLUDE`, else none | regular expression on the names of the direct dependencies of `DEPENDS`, for those left out of the measurement |

**Creates**

- `<prefix>-compile-cost`, which deletes the CSV, cleans the build tree, then rebuilds `DEPENDS` (`--clean-first`)
- `<prefix>-compile-cost-report`, which runs `<prefix>-compile-cost`, then writes three files to `compile-cost/`
  under the build tree:
  - `summary.md`, written for a job summary
  - `<prefix>-compile-cost.md`, a table of every unit
  - `<prefix>-compile-cost.json`, the totals and the figures of each module, for a series of measurements
- with `EXCLUDE`, `<prefix>-compile-cost-units`, which builds the units of `DEPENDS` that the expression does not
  match, and which the measurement rebuilds in place of `DEPENDS`

**Sets**

- `-fproc-stat-report=<build>/compile-cost/<prefix>-compile-cost.csv` as an `INTERFACE` compile option, and the same
  as an `INTERFACE` link option (`<build>` is the binary directory of the project)

**Requires**

- the target `DEPENDS`, which the unit functions create under its default name
- `python3`, which writes the report

**Notes**

- Clang appends a line for each compiler process: its wall time, CPU time, and peak resident memory.
- The figures are per process, so they are independent of `-j`. Recording them has no measurable cost.
- The flag also records the linker, under its own name in the first column. Such a line is the measure of an
  executable rather than of a unit.
- The report leaves executables out of the unit count and the totals, and lists them in a separate table.
- The measurement rebuilds what it measures. Clang appends to the CSV, so an earlier line would be added to the new
  ones, and an up-to-date unit would write no line.
- The rebuild runs with the parallelism of `CMAKE_BUILD_PARALLEL_LEVEL`, as any `cmake --build` does.
- Peak memory is never summed, since the peaks belong to processes that do not run simultaneously. The report lists
  the heaviest unit, the median, and the ninth decile instead (the peak exceeded by a tenth of the units).
- CPU time is summed, as compiling two units costs the sum of the two.
- The delta flags a unit whose peak grew by more than 5 % and 16 MiB.
- Across two runs of identical code in a hosted runner, peak memory is reproducible to the MiB, while CPU time varies
  by a fifth. A memory delta is a signal, and a time delta of that order is noise.
- If `EXCLUDE` or `COPA_COMPILE_COST_EXCLUDE` is set, the call must follow the declaration of the units, since a unit
  added to `DEPENDS` afterward is not measured. If no unit is declared before the call, or if the expression matches
  every unit, the configure step fails.
- If another aggregate is a dependency of `DEPENDS`, `EXCLUDE` can leave it out as a whole, and cannot select its units.
- The [compile cost workflow](https://github.com/jfalcou/copacabana/wiki/Compile-Cost-Workflow) sets
  `COPA_COMPILE_COST_BASELINE` to its downloaded reference, and `COPA_COMPILE_COST_EXCLUDE` to its input `exclude`.
- [`copa_setup_doxygen`](@ref copa_setup_doxygen) publishes `compile-cost.html` beside the documentation, a reader
  for the CSV attached to a run.
- If a measurement (and optionally a baseline) is dropped into `compile-cost.html`, the page displays the distribution,
  the modules, the links, and every unit. Each chart can be saved as a PNG. The file is processed in the browser, and is
  never transmitted.
- If the project declares its GitHub repository through
  [`copa_project_version`](@ref copa_project_version), the page also draws the series of measurements stored in the
  branch `ct-measures`.

**Example**

The measurement is enabled by an option of the project. It leaves out the units of the directory `doc/`, whose names
start with `doc.`:

@snippet compile-cost/CMakeLists.txt compile-cost

```sh
cmake -S . -B build -DCMAKE_CXX_COMPILER=clang++ -DMYLIB_COMPILE_COST=ON
cmake --build build --target mylib-compile-cost-report
cat build/compile-cost/summary.md
```

## copa_setup_time_trace {#copa_setup_time_trace}

`copa_setup_time_trace` breaks the compile time of each unit down by phase, template, and function. The results
are ranked across the build.

```cmake
copa_setup_time_trace( <target> [PREFIX <name>] [DEPENDS <target>] [SCAN <dir>] )
```

**Parameters**

| Name | Default | Effect |
|---|---|---|
| `<target>` | required | interface target to which the flag is added |
| `PREFIX` | the project name in lowercase | prefix of the generated target, also used by the default of `DEPENDS` |
| `DEPENDS` | `<prefix>-test` | the target that builds the units to trace |
| `SCAN` | `<build>/test` | the tree the traces are collected from |

**Creates**

- `<prefix>-time-trace`, which deletes the traces and the object files of an earlier build under `SCAN`, rebuilds
  `DEPENDS`, collects the traces into `time-trace/capture.bin` under the build tree, and prints the ranking of
  ClangBuildAnalyzer

**Sets**

- `-ftime-trace` as an `INTERFACE` compile option

**Requires**

- the target `DEPENDS`, which the unit functions create under its default name
- [ClangBuildAnalyzer](https://github.com/aras-p/ClangBuildAnalyzer), found in the `PATH` if it is installed, built
  from source at 1.6.0 otherwise

**Notes**

- The time trace measures what the compile cost does not: the headers, templates, and functions that consume the time
  inside a unit.
- Tracing slows the compilation and writes about a megabyte for each unit, so no reusable workflow of
  **COPACABANA** runs the time trace.
- The default `SCAN` is the test tree rather than the whole build directory. ClangBuildAnalyzer built from source
  puts its own sources under `_deps`, including about thirty JSON fixtures that the aggregation would count as traces.
- The object files are deleted with the traces, since a trace is written only when its unit compiles.
- The cleanup is a step of the target rather than a separate target, because no custom target can be ordered before
  the build of another. A tree where half of the traces come from an earlier build would aggregate two states.

**Example**

The ranking of the units that link against `mylib_tests` is printed by one target:

@snippet{trimleft} compile-cost/CMakeLists.txt time-trace

```sh
cmake --build build --target mylib-time-trace
```

## copa_setup_heavy_pool {#copa_setup_heavy_pool}

`copa_setup_heavy_pool` puts the heaviest units of a measurement in a Ninja pool. A build compiles no more of them at
once than the depth of the pool, which is the value of the cache variable `<PROJECT>_HEAVY_POOL`. By default, the depth
is `0`, and no pool is declared.

```cmake
copa_setup_heavy_pool( LIST <file> [POOL <name>] )
```

**Parameters**

| Name | Default | Effect |
|---|---|---|
| `LIST` | required | file of the targets to hold back, one per line, a line that opens on `#` being a comment |
| `POOL` | `heavy` | name of the Ninja pool |

**Sets**

- `<PROJECT>_HEAVY_POOL`, if it is not set already
- if the depth is not `0`, the `JOB_POOLS` global property, and `JOB_POOL_COMPILE` on each target of the list

**Notes**

- `compile_cost.py`, in `copacabana/cmake/asset/`, writes the list. Its input is the CSV of a measurement by
  `copa_setup_compile_cost`, and its output is every target with a unit peaking at 1.5 GiB or more. The option
  `--heavy-gib` changes the threshold. If CPM fetched **COPACABANA** into the build tree, the command is:

  ```sh
  python3 build/_deps/copacabana-src/copacabana/cmake/asset/compile_cost.py \
          build/compile-cost/mylib-compile-cost.csv --heavy cmake/heavy-units.txt
  ```

- The file contains a comment line, then a target name per line:

  @include compile-cost/cmake/heavy-units.txt

- The depth depends on the machine, so the job sets the variable: `3` for a runner whose memory accommodates three
  such units simultaneously.
- The call can be placed anywhere in the project. The pool is applied to the targets at the end of the top directory
  of the project, after their declaration by the test directory.
- The file is read only if the depth is not `0`. The configure step then fails if the file is missing.
- A listed target that the configure step never declares is skipped.
- Job pools apply to the Ninja generators alone.

**Example**

The units of a list are compiled three at a time at most:

@snippet compile-cost/CMakeLists.txt heavy-pool

```sh
cmake -S . -B build -G Ninja -DMYLIB_HEAVY_POOL=3
```
