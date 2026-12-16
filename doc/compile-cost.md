# Compile cost {#compile-cost}

`copa_setup_compile_cost` measures peak memory and CPU time per translation unit. `copa_setup_time_trace`
breaks the compile time of a unit down by header, template, and function.

Both add a Clang flag to the `INTERFACE` target given as their first argument (only the targets that link against it
are measured).

If the compiler is not Clang, both stop the configure step (GCC provides neither `-fproc-stat-report` nor
`-ftime-trace`).

`copa_setup_heavy_pool` restricts the heaviest measured units to a Ninja pool.

## copa_setup_compile_cost {#copa_setup_compile_cost}

`copa_setup_compile_cost` records peak memory and CPU time for each compilation and link of the measured units, and
adds targets that run the measurement and write a report.

```cmake
copa_setup_compile_cost( <target> [PREFIX <name>] [DEPENDS <target>] [BASELINE <csv>] [EXCLUDE <regex>] )
```

**Parameters**

| Name | Default | Effect |
|---|---|---|
| `<target>` | required | interface target that receives the flag |
| `PREFIX` | project name in lowercase | prefix of the generated targets, also used in the default `DEPENDS` |
| `DEPENDS` | `<prefix>-test` | target that builds the units to measure |
| `BASELINE` | `COPA_COMPILE_COST_BASELINE`, else none | earlier CSV, for a delta column |
| `EXCLUDE` | `COPA_COMPILE_COST_EXCLUDE`, else none | regular expression matching the direct dependencies of `DEPENDS` to leave out of the measurement |

**Creates**

- `<prefix>-compile-cost`, which deletes the CSV, cleans the build tree, then rebuilds `DEPENDS` (`--clean-first`)
- `<prefix>-compile-cost-report`, which runs `<prefix>-compile-cost` and then writes three files to `compile-cost/` in
  the build tree:
  - `summary.md`, for a job summary
  - `<prefix>-compile-cost.md`, a table of every unit
  - `<prefix>-compile-cost.json`, totals and per-module figures, for a series of measurements
- with `EXCLUDE`, `<prefix>-compile-cost-units`, which builds the units of `DEPENDS` that the expression does not
  match. The measurement rebuilds it instead of `DEPENDS`.

**Sets**

- `-fproc-stat-report=<build>/compile-cost/<prefix>-compile-cost.csv` as an `INTERFACE` compile option and as an
  `INTERFACE` link option, where `<build>` is the binary directory of the project

**Requires**

- the `DEPENDS` target, which the unit functions create as `<prefix>-test`
- `python3`, to write the report

**Notes**

- Clang appends one line per compiler process: its wall time, CPU time, and peak resident memory.
- Figures are per process, so they do not depend on `-j`. Recording them has no measurable cost.
- The flag also records each link, with the linker's name in the first column. These lines measure executables,
  not units.
- The report leaves executables out of the unit count and the totals, and lists them in a separate table.
- The measurement rebuilds every unit it measures. Clang appends to the CSV, so earlier lines would add to the new ones,
  and an up-to-date unit would write no line.
- The rebuild runs with the parallelism of `CMAKE_BUILD_PARALLEL_LEVEL`.
- Peak memory is never summed, since peaks belong to processes that do not run simultaneously. The report lists
  the heaviest unit, the median, and the ninth decile instead (the peak exceeded by a tenth of the units).
- CPU time is summed.
- The delta flags a unit whose peak grew by more than 5 % and 16 MiB.
- Across two runs of identical code on a hosted runner, peak memory matches to the MiB and CPU time varies by a fifth,
  so a time delta of that order is noise.
- If `EXCLUDE` or `COPA_COMPILE_COST_EXCLUDE` is set, the call must come after the units are declared: a unit added to
  `DEPENDS` afterward is not measured. The configure step fails if no unit is declared before the call or if
  the expression matches every unit.
- If another aggregate target is a dependency of `DEPENDS`, `EXCLUDE` leaves it out as a whole. Its units
  cannot be excluded separately.
- The [compile cost workflow](@ref compile-cost-workflow) sets `COPA_COMPILE_COST_BASELINE` to its downloaded
  reference and `COPA_COMPILE_COST_EXCLUDE` to its `exclude` input.
- [`copa_setup_doxygen`](@ref copa_setup_doxygen) writes `compile-cost.html` beside the documentation. The page
  displays the CSV attached to a run.
- Drop a measurement, and optionally a baseline, onto `compile-cost.html` to see the distribution, modules, link steps,
  and every unit. Each chart can be saved as a PNG. The browser reads the file and uploads nothing.
- If the project declares its GitHub repository with [`copa_project_version`](@ref copa_project_version), the page
  also draws the measurement series stored on the `ct-measures` branch.

**Example**

The measurement is enabled by a project option, and leaves out the `doc/` units, whose target names start with `doc.`:

@snippet compile-cost/CMakeLists.txt compile-cost

```sh
cmake -S . -B build -DCMAKE_CXX_COMPILER=clang++ -DMYLIB_COMPILE_COST=ON
cmake --build build --target mylib-compile-cost-report
cat build/compile-cost/summary.md
```

## copa_setup_time_trace {#copa_setup_time_trace}

`copa_setup_time_trace` breaks down the compile time of each unit by phase, template, and function, and ranks the
results across the build.

```cmake
copa_setup_time_trace( <target> [PREFIX <name>] [DEPENDS <target>] [SCAN <dir>] )
```

**Parameters**

| Name | Default | Effect |
|---|---|---|
| `<target>` | required | interface target that receives the flag |
| `PREFIX` | project name in lowercase | prefix of the generated target, also used in the default `DEPENDS` |
| `DEPENDS` | `<prefix>-test` | target that builds the units to trace |
| `SCAN` | `<build>/test` | tree the traces are collected from |

**Creates**

- `<prefix>-time-trace`, which deletes traces and object files left by an earlier build under `SCAN`, rebuilds
  `DEPENDS`, collects traces into `time-trace/capture.bin` in the build tree, and prints the ClangBuildAnalyzer
  ranking

**Sets**

- `-ftime-trace` as an `INTERFACE` compile option

**Requires**

- the `DEPENDS` target, which the unit functions create as `<prefix>-test`
- [ClangBuildAnalyzer](https://github.com/aras-p/ClangBuildAnalyzer), found in `PATH` if installed, or else built from
  source at 1.6.0

**Notes**

- Tracing slows compilation and writes about a megabyte per unit, so no **COPACABANA** reusable workflow runs the time
  trace.
- The default `SCAN` is the test tree, not the build directory, because ClangBuildAnalyzer built from source puts its
  sources under `_deps`, with about thirty JSON fixtures that the aggregation would count as traces.
- Object files are deleted along with traces, since a trace is written only when its unit compiles.
- The cleanup is a step of the target, because CMake cannot order a custom target before another target's build.
  Without it, traces of an earlier build would mix with the new ones.

**Example**

One target prints the ranking of the units that link against `mylib_tests`:

@snippet{trimleft} compile-cost/CMakeLists.txt time-trace

```sh
cmake --build build --target mylib-time-trace
```

## copa_setup_heavy_pool {#copa_setup_heavy_pool}

`copa_setup_heavy_pool` puts the heaviest units of a measurement in a Ninja pool. Ninja compiles at most
`<PROJECT>_HEAVY_POOL` of them in parallel. That cache variable is the pool depth. Its default, `0`, declares no pool.

```cmake
copa_setup_heavy_pool( LIST <file> [POOL <name>] )
```

**Parameters**

| Name | Default | Effect |
|---|---|---|
| `LIST` | required | file of the targets to hold back, one per line, where a line that starts with `#` is a comment |
| `POOL` | `heavy` | name of the Ninja pool |

**Sets**

- `<PROJECT>_HEAVY_POOL`, if it is not already set
- if the depth is not `0`, the `JOB_POOLS` global property, and `JOB_POOL_COMPILE` on each listed target

**Notes**

- `copacabana/cmake/asset/compile_cost.py` writes the list. It reads the CSV of a `copa_setup_compile_cost`
  measurement and writes every target with a unit peaking at 1.5 GiB or more. The `--heavy-gib` option changes the
  threshold. If CPM fetched **COPACABANA** into the build tree, the command is:

  ```sh
  python3 build/_deps/copacabana-src/copacabana/cmake/asset/compile_cost.py \
          build/compile-cost/mylib-compile-cost.csv --heavy cmake/heavy-units.txt
  ```

- The file contains a comment line, then one target name per line:

  @include compile-cost/cmake/heavy-units.txt

- The depth depends on the machine, so the CI job sets it, for example to `3` on a runner with enough memory for three
  heavy units in parallel.
- The call can appear anywhere in the project. It assigns the pool to the listed targets at the end of the top-level
  directory, after the test directory declares them.
- The file is read only if the depth is not `0`, and the configure step then fails if the file is missing.
- A listed target that the configure step never declares is skipped.
- Job pools apply only to the Ninja generators.

**Example**

No more than three listed units are compiled simultaneously:

@snippet compile-cost/CMakeLists.txt heavy-pool

```sh
cmake -S . -B build -G Ninja -DMYLIB_HEAVY_POOL=3
```
