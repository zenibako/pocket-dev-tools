# Revision experiments

This extension follows [ARCHITECTURE.md](../ARCHITECTURE.md) and the checkpoint
workflow in [fullframe/README.md](../fullframe/README.md). The original tooling,
frozen inputs and baseline evidence remain unchanged. These experiments use the
same pinned os25 CPU and memory RTL with independent source snapshots.

The revision adapter recognizes the historical `ut_*` platform layout and the
current `of_*` layout. Historical source selection is preserved. Current builds
read the Makefile's declarative `SRCS` list, including the selected game's
platform module and Zstandard; PC/SDL-only sources and source paths outside the
private snapshot are rejected. Only a checked declarative prefix is evaluated:
shell functions, recipes and included build/deploy rules are never executed.
Flags retain their quoted C string values, and unrelated asset migration checks
do not alter private input placement.

Current tracing observes the `OpWord` dispatch and obtains the code index from
`currentCallFrame`. Frame-boundary state checks reject an active call frame,
environment or exception stack and traverse persistent constructor statics.
Historical hooks and cleanup remain supported. Timing builds add no opcode or
event calls; ELF checks still reject retained trace hooks. Deterministic settings
use `BS_*` for current sources and `UT_*` for historical sources, with seed 7,
uncapped execution, no presentation waits and the configured native-script gate.

These are source adapters for the existing substituted platform. Native
production save-state services are disabled, async reads report unavailable,
and ordinary reads retain the private synchronous file bridge. The harness does
not reproduce the production kernel, save-state service or storage ABI. Focused
adapter checks run with `python3 -m unittest -v test_bench_adapter test_experiments`;
complete QEMU capture and RTL replay remain required for each selected revision.

Current captures resolve their process directory as the virtual `/frame-assets`
root. The file bridge maps that namespace to the private asset directory in both
QEMU and RTL, keeping capture output paths out of live game state. Other absolute
roots and parent paths are rejected. The older current-port Makefile's exact
native-state fingerprint probe is omitted with the disabled native save-state
service; arbitrary shell expressions remain rejected. These substitutions are
recorded in build metadata and do not establish production filesystem parity.

Current startup uses a long-range transfer to restore larger SDRAM images;
historical startup remains unchanged. Preparation verifies the interpreter's
standalone symbol or, for optimized current SDRAM builds, its concrete DWARF
inline ranges and containing caller. Every inline range must fit in SDRAM;
prepared metadata records the placement kind, entry and ranges. BRAM still
requires a standalone interpreter in application BRAM. Interpret BRAM/SDRAM
timing deltas as whole compiled configurations: compiler inlining can differ.

Use the [routine regression gate](../docs/REGRESSION.md) to register completed
baseline cases once and check independently exported software revisions against
their preserved evidence.

For cache diagnostics on an already verified case, use the separate
[passive observer](../cacheprobe/README.md). Its independent copies preserve
the case’s firmware, checkpoints, frame cycles and output oracles; see the
[f1d8542 Speed results](../cacheprobe/RESULTS.md) for measured refill tails and
both function rankings.

The [draw-cost comparison](2026-10-10-draw-cost-results.md) records all seven
experiment switches at revision 0134a2f, verified frame replays, and the device
rows, profiler and early-culling controls. These are three-frame simulated samples;
the device measurements cover complete benchmark sections.

The [transformed-bounds cull follow-up](2026-10-10-cull-reuse-results.md) compares
base and revised cull after rebasing onto main `e83f1c7`, with fresh dodge/field
cases. Outputs match; cull is slightly slower in both timing samples.

The [remaining experiment screen](2026-10-10-remaining-experiments.md) uses fresh
same-source controls at `bbea9be`, after rebasing onto main `e83f1c7`. Texture
fast-hit and profiler compile-out pass both games' sampled output checks. Texture
helps only the field sample modestly; profiler removal saves Deltarune time but
loses script diagnostics. Neither is established as a shared default improvement.
The subsequent `79ab365` device base/tex/base bracket records a small texture
gain: 0.41% for the Speed route, with matching surrounding base route times.
The device source includes newer main optimizations than the harness snapshot.

The [feature-preserving profiler follow-up](2026-10-10-profiler-off-results.md)
compares `79ab365` and `0f4afe1`, based on main `05b0eef`. Script times stays in
the debug menu. Timing builds improve 0.51% in Undertale Speed, 0.30% in
Deltarune Speed, and 0.79% in Deltarune Accuracy; all twelve positive and
negative RTL controls and output comparisons pass. Device testing remains.

The [rebased profiler comparison](2026-10-10-profiler-rebase-results.md) repeats
that matrix on main 308c17c using fresh e484ccc/86140c1 snapshots, and prepares
separate feature-preserving base/profiler Pocket entries.

The [Pocket profiler result](2026-10-11-profiler-device-results.md) measures the
rebased pair: all seven Deltarune Speed scene means improve and the route saves
0.88%. Accuracy also improves in all seven scenes, saving 0.45% over its route.
There is one independent pair per mode; repeatable variance remains unmeasured.

The [combined main comparison](2026-10-11-combined-main-results.md) tests merged
profiler and texture-I/O changes at dd28a6e against 6100fcc. All sampled output
and negative checks pass; Deltarune timing means improve 2.01% in Speed and 1.09%
in Accuracy. The adapter uses modeled file reads and the frozen standalone
128-pixel texture packs; physical DMA and the new embedded pack layout remain
separate validation work.

The [rebased device reports](2026-10-11-rebased-device-results.md) confirm
the embedded 64-pixel pack runs on the Pocket. The latest route is 1.46% quicker
than the preceding unlabelled report, but battle draw counts differ; it does not
isolate optimization gains. Accuracy saves 5.39% over its route against the
older FAST308 profiler build, with matching rounded draw counts; dodge saves
17.05%. That historical comparison includes all intervening merged changes.

## Export and run revisions

Import the original frozen inputs using [SETUP.md](../SETUP.md), and prepare the
full-frame toolchain and RTL using the original workflow first. Revision export
reads Git objects only; it does not build from or modify the supplied checkout.
The repository must contain the original frozen revision as well as the requested
revision. Private assets are copied from the verified original inputs.

```sh
python3 experiments.py snapshot --name baseline-f1 --revision f1d8542 --repo /path/to/port
python3 experiments.py snapshot --name candidate-1ae --revision 1ae1496 --repo /path/to/port
python3 experiments.py run --snapshot baseline-f1 --kind both --compiler /absolute/path/to/riscv64-elf-gcc
python3 experiments.py run --snapshot candidate-1ae --kind both --compiler /absolute/path/to/riscv64-elf-gcc
```

Each command prints its `CASE` path. Use those exact paths in subsequent commands:

```sh
python3 experiments.py compare --baseline BASELINE_CASE --candidate CANDIDATE_CASE --output build/review/comparison.json
python3 experiments.py report --cases BASELINE_CASE CANDIDATE_CASE --output build/review/results.json
python3 experiments.py replay --case CANDIDATE_CASE --traffic scanout
python3 experiments.py replay --case CANDIDATE_CASE --negative
```

Comparison prints `identical` or the first differing frame and field, exits 2 for
a difference, and retains both PPMs for every differing pixel frame. It compares
SHA-256 of raw RGB555 pixels, SHA-256 of raw interleaved stereo PCM and sample-pair
count. Pointer-bearing state hashes are excluded across builds. Input, source,
ELF and capture hashes must still match before comparison/reporting.

Snapshots and case directories live under ignored `experiments/`. Existing
snapshot names cannot be overwritten. Every snapshot records the exact revision,
parent manifest, exported source hashes, optional patch hash and new manifest.
Every case copies tooling and inputs independently; on macOS APFS clones share
storage blocks until written. Docker mounts only that case at `/work`; source
roots, active worktrees and SD cards are never mounted. Case identity includes
configuration and adapter/launcher hashes, so changed tooling gets a new case
while old evidence remains available through `replay`, `compare` and `report`.
An interrupted incomplete case is retained rather than silently reused.

For a renderer regression probe, export another name with `snapshot --patch
/path/to/change.patch`. Patches are restricted to runner C/header sources and
applied only inside the new private snapshot.

## Runtime platforms

`--cpu-platform` selects the CPU and RTL that replay runs on:

| Platform | Runtime | Clock | os20 data cache |
| --- | --- | --- | --- |
| `rt95-os20` (default), `rt95-os25` | pocket-runtime-ad16c2c, core 1.0 | 95 MHz | 128 KB |
| `rt-os20`, `rt-os25` | pocket-runtime-19d9d50, API 0.9.1 | 100 MHz | 64 KB |
| `os25` | frozen model in `inputs/` | 100 MHz | - |

Each runtime lock in [`runtimes/`](../runtimes/) pins the RTL sources and the exact
VexiiRiscv netlists fitted into the released `os20.rbf_r` and `os25.rbf_r`. All
ports ship os20. Runs created before core 1.0 used `os25` by default; pass
`--cpu-platform os25` to extend one. Case identities on the older platforms change
only through the adapter hashes. `regression.py` reuses the platform its baseline
recorded. Compare cases only on the same platform: a 95 MHz case differs from a
100 MHz one in RTL and cache size as well as clock, so do not rescale one into the
other.

Import the runtime once from a local openfpgaCore clone and the directory that
holds the pinned netlists (generated files; the import checks every hash). Add
`--runtime pocket-runtime-19d9d50` for the older one:

```sh
python3 runtimes.py import --core /path/to/openfpgaCore --netlists /path/to/VexiiRiscv
python3 runtimes.py verify
python3 experiments.py run --snapshot NAME --game undertale --window flowey --kind timing \
  --alignment --loop-align 8
```

The import reads Git objects for the pinned commit only and stays private under
`runtimes/<id>/`. Each platform is built once into `experiments/platform/`,
keyed by the replay adapter and netlist hash, and copied into each case. The
platform is recorded in the case configuration as `cpu_platform`; reports pair
traced and timing cases only on the same platform.

Verilator runs the real netlists, so dual issue, the os20 data cache,
radix-4 division, reduced-accuracy FMA and open-row tracking are modeled as
fitted. The case records its clock when it is not 100 MHz, and audio pacing,
scanout cadence, SDRAM refresh and `simulated_ms` follow it. On `rt95-os25` the
arbiter's GPU write pipeline is not modeled; GPU traffic is idle in these replays.
Scanout contention beyond `--traffic scanout`, interrupts, the audio
hardware, SD latency, the production allocator and OS services, and the FPGA
timing miss are not. The existing cache/pipeline observers were validated on
single-issue os25 only; do not apply them to the os20 platforms without new checks.

The QEMU capture oracle uses IEEE fused multiply-add, like os25. The os20 CPU
uses `--fma-reduced-accuracy`. A float result that differs only on os20 would
fail its QEMU oracle; compare `rt95-os20` against `rt95-os25` RTL outputs (same
snapshot and configuration) to separate that from a port regression. The
[19d9d50 results](https://github.com/zenibako/pocket-dev-tools/issues/6) found identical
outputs in all sampled frames and compare simulated ratios with the Pocket.

## Windows and switches

| Game | `--window` | Frames | Captured scene |
| --- | --- | --- | --- |
| Undertale | `flowey` | 2400–2402 | Flowey battle |
| Deltarune Chapter 1 | `field` | 2800–2802 | Party walking in the field |
| Deltarune Chapter 1 | `bmenu` | 3120–3122 | Benchmark menu/attack section, attack meters |
| Deltarune Chapter 1 | `dodge` | 3323–3325 | Enemy turn / dodging |

These are three-frame samples of `platform/ut_bench.c`'s route with seed 7 and
fresh volatile saves. Field and menu/attack reference images were inspected.
They do not cover every frame in those sections or every battle.

- `--mode accuracy` uses `--bench`; `--mode speed` uses `--bench-smooth`.
- `--kind trace|timing|both` creates separate executables. Traced builds retain
  per-opcode/event hooks and PCM checks. Timing builds contain neither
  `frame_tick` nor `frame_event` (ELF symbols checked), and omit in-loop PCM
  hashing. They still check same-binary state, pixels, VM cleanup and memory
  delivery. Capture/report metadata labels every cycle count by build kind.
- `--variant bram|sdram` selects interpreter placement. `--traffic quiet|scanout`
  selects diagnostic display contention. Validation/output are outside timing;
  replay starts with cold CPU caches at the restored process checkpoint.
  These comparisons describe whole compiled configurations, including code layout
  and compiler inlining choices. A current SDRAM build may inline the interpreter
  into `VM_executeCode`; preparation then verifies its concrete DWARF ranges and
  records their entry and extent. BRAM retains its dedicated interpreter symbol.
  The adapter preserves the compiler's inlining behavior.
- `--profile port` reads the copied port Makefile's declarative CFLAGS/BS_DEFS
  prefix. It has no global `OF_PC` or additional alignment flags. A local SDK
  declaration shim includes SDK types in host-declaration mode, then undefines
  `OF_PC`, so game/port device branches compile. Kernel service-table/ecall ABI
  is **not reproduced**. Async storage is disabled through explicit stubs.
- `--profile legacy` uses global `OF_PC`, 64-byte function/loop alignment and
  disabled native replacements. The untouched original fullframe workflow is
  the authoritative reproduction of the original numerical baseline.
- Native script replacements default on for `port`, off for `legacy`;
  `--native enabled|disabled` overrides this explicitly. Removing `OF_PC`
  otherwise changes this behavior because the port's `UT_NO_NATIVE` environment
  gate is a PC-only branch. Compare matching native settings.
- `--compiler container` uses the existing Ubuntu GCC 13.2.0 image; an absolute
  GCC path uses the host toolchain. Tested Homebrew GCC is **16.2.0**. The measured
  card compiler version was not supplied or verified and is recorded as null.
- `--alignment` explicitly adds 64-byte function/loop alignment. The copied SDK
  `sdk.mk` also adds these flags in ordinary device builds, contrary to the
  review's description of the measured card. This extension's `port` default
  intentionally follows the request for no extra alignment. Exact card flag
  parity remains unverified.
  Add `--loop-align 8` to match the SDK of pocket-runtime-19d9d50, whose
  `sdk.mk` keeps `-falign-functions=64` but aligns loops to 8 bytes. The value
  is part of the case identity only when given, so older cases keep theirs.
- `--extra-cflags='-DUT_CACHED_HELD_ROWS'` applies ordered experiment defines
  and undefines after the port defaults. Only single `-DNAME[=VALUE]` and
  `-UNAME` tokens are accepted; include, output, plugin and linker options
  are rejected. The exact tokens participate in case identity and appear in
  build metadata. For the profiler control use
  `--extra-cflags='-UENABLE_VM_GML_PROFILER'`. These switches create independent
  builds from the same frozen revision; they do not change source snapshots.

## Optional cost assumptions

The default is cached framebuffers, zero charged clock cost and fixed 800-pair
consumption. Optional costs do not change the original fullframe evidence:

```sh
python3 experiments.py run --snapshot device-871 --kind timing --compiler /absolute/path/to/riscv64-elf-gcc --framebuffer uncached --clock-cost 1680 --audio realtime
```

`--framebuffer uncached` places both buffers at `0x53a00000` onward, sharing SDRAM
physical storage at `0x13a00000` outside the harness heap. The copied fabric routes
both `0x10xxxxxx` and `0x50xxxxxx` to SDRAM; the CPU's PMA marks the latter uncached.
QEMU maps the alias and captures a separate framebuffer checkpoint; RTL restores
that physical checkpoint. The uncached option passed replay for both supplied
device revisions. This verifies the copied RTL alias, **not** the framebuffer
mapping of the measured v0.7 card or its measured pixel access latency.

Every build counts clock reads. `--clock-cost 1680` busy-waits at least 1,680
100 MHz cycles per RTL read (16.8 microseconds), including poll overhead. This
charges the supplied cost without implementing a kernel trap. Returned game time
remains the deterministic 16,666,667 ns-per-frame clock; game time does not follow
simulated slow-frame wall time.

`--audio realtime` polls elapsed RTL cycles and consumes at 48,000 stereo sample
pairs/second, retaining fractional consumption. It reports submitted, consumed
and underrun pair counts. Consumption excludes validation time between frames;
there is no hardware audio engine, interrupt or DMA traffic. QEMU capture retains
fixed consumption because it has no matching RTL-cycle clock. Its PCM hash/count
are therefore **explicitly excluded** from realtime RTL oracles. Cross-build PCM
comparison refuses realtime cases; use fixed audio for regression checks.
Underrun counts are model observations, not physical Pocket measurements.

## Verified observations (2026-10-10)

`f1d8542` versus `1ae1496` Deltarune dodging: all three Accuracy frames have
identical raw pixels, PCM and pair counts; the same comparison passes in Speed.
A private candidate renderer patch (`swr->fb[0] ^= 1` before presentation) still
passes its same-build QEMU/RTL oracle, but cross-build comparison rejects frame
3323's pixels and reports exactly one changed pixel in each frame, retaining both
PPMs. This demonstrates why same-build replay alone misses renderer regressions.

Traced versus timing outputs match in both modes for Deltarune dodge, field and
menu/attack, and Undertale Flowey, with fixed audio. Both games have
repeat captures and complete RTL replay. Traced and timing corrupted state
oracles are rejected. The legacy/container profile also passed Undertale replay.
The preserved original aggregate still passes all eight configurations, 24 frame
rows and four negative oracles, with all 1,631 frozen inputs unchanged.
The new candidate Accuracy cases also pass both games × SDRAM/BRAM ×
quiet/scanout for both traced and timing builds: 16 configurations, 48 frame rows
and eight rejected bad state oracles. Placement and traced/timing output
comparisons are identical for both games. This matrix uses fixed audio;
optional-cost cases were separately verified with BRAM/quiet.

Deltarune BRAM/quiet, port profile, Homebrew GCC 16.2.0, native scripts enabled,
Accuracy, cached framebuffer, free clock and fixed audio:

| Revision | Traced mean simulated ms | Timing mean simulated ms | Removed instrumentation ms |
| --- | ---: | ---: | ---: |
| `f1d8542` | 216.869 | 205.943 | 10.926 |
| `1ae1496` | 153.633 | 144.068 | 9.565 |

These differ from the original 318–355 ms traced baseline because the compiler,
build profile and native script acceleration also changed. Removing hooks alone
accounts only for the within-row traced/timing difference.

Timing builds with uncached framebuffer, 1,680-cycle clock charge, proportional
audio, native replacements enabled, GCC 16.2.0, BRAM/quiet:

| Revision | Mean simulated ms | Supplied device ms | Difference |
| --- | ---: | ---: | ---: |
| `871c651` | 243.310 | 220.4 | +22.910 ms (+10.39%) |
| `72eed8e` | 319.901 | 247.3 | +72.601 ms (+29.36%) |

No cost was tuned to approach these numbers. Three cold-cache frames are being
compared with a longer device benchmark section mean. The direction of the
revision change agrees, but the magnitude does not establish predictive accuracy.

The remaining difference cannot be assigned quantitatively to review items a–e
without controlled device artifacts and measurements. (a) Clock cost is a busy
wait around a virtual clock, not the real kernel. (b) The measured card alias and
pixel latencies are unconfirmed. (c) Audio submission counts disagree with device
observations: `871c651` submits 7,874–12,030 pairs/frame, exceeding the supplied
3,500–4,900 range; `72eed8e` submits 832–10,162, with 7,989–9,295 simulated
underrun pairs/frame. (d) Card compiler version and effective alignment flags are
unknown. (e) Allocator, storage/OS services and ABI remain substitutes. The sample
window, cold caches and native setting add comparison constraints. These limits
are visible in machine-readable reports; this harness does not yet answer exact
milliseconds saved on the physical Pocket.

Earlier realtime cases `481ad5453d4ba50f` and `0d1e9f41a09f81d0` dropped
consumption after the final game queue poll. They remain saved for diagnosis and
are excluded from the final report. Corrected cases are `a45eb6e5681bef97` and
`8056356773aff18f`. The launcher now rejects any realtime result whose consumed
pair count fails to cover the complete timed frame (with a small boundary margin).

Local private evidence: `build/review/results.json`, `accuracy-comparison.json`,
`speed-comparison.json`, `pixel-probe-comparison.json`, comparison PPM pairs,
case-specific ELF/maps, source/config hashes, captures, RTL results and logs.
Run the report command again after selecting cases or adding scanout results;
it verifies evidence hashes before calculating means. No assets or captured game
data belong in commits.
