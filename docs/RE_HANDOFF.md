# TH04 current handoff

> Current workflow: follow the **Highest priority** section in `AGENTS.md`.
> Prefer affected exact comparisons and useful Markdown knowledge. Ordinary
> notes do not require full CI, native replay or document-hash/pin refreshes.
> Older broad validation instructions apply only when their impact is relevant.

## DOS reconstruction (2026-12-19)

The DOS MAIN, OP, MAINE and ZUN.COM meet TH08's position-independence
checks. Every linked reference is checked against its OMF fixup, and the
programs were relinked with every module separated or in reverse order. On
four whole-game routes and the bundled demos, the moved programs match the
unmoved build frame for frame.
[PI evidence](reconstruction/product/TH04_DOS_POSITION_INDEPENDENCE.md).

Against the original game, the same routes give identical state, save files
and MAIN screens. The cold replay of all 265 MAIN exact units passes
(`ev-th04-main-exact-replay-full-pi`).

Product code is compared with the original in these ways:

- Every game function of MAIN, OP and MAINE is found in its original with
  fixed-up fields masked, and every reference names the same original
  symbol: MAIN 668, OP 236, MAINE 206, none missing
  ([review](reconstruction/product/TH04_ORIGINAL_CODE_REVIEW.md)). The
  product's deliberate fixes and optimizations are gone from the DOS build;
  OP's and MAINE's modules follow the original's composition, order and word
  alignment.
- Every library routine the game calls was run against the original in a
  CPU, in each program
  ([library differential](reconstruction/product/TH04_LIBRARY_DIFFERENTIAL.md)).
- MAIN, OP and MAINE link master.lib's own code, byte-identical to the
  original in each, and only the members each original contains
  ([master.lib](reconstruction/product/TH04_MASTER_LIB_ASSEMBLY.md)).
- The four bundled demos and the Normal, Extra, Marisa and Good Ending
  routes are identical to the original in every logged field, screen and
  saved file, the verdict's slowdown figures included.

Known remaining differences: the executables are not identical as files.
Their module and data order differs, and the original OP, MAINE and ZUN.COM
are DIET packed. The
data that found code references and all relocations match, except the `90h`
fill after `vsync_OldMask`, which TASM 5 does not write. The OP/MAINE/ZUN
decoded-function replays were retired with their deleted inputs.

Whole executables identical as files were judged not worth their cost on
2026-12-19: every function, the referenced data, the relocations and the
behaviour already match.

## Portable Windows build

The native Windows x64 port lives on `port/modern-64`; `main` remains the
DOS reconstruction. Setup and builds are in [PORTABLE.md](PORTABLE.md) and
[PREPARE_DATA.md](PREPARE_DATA.md). Product identities, test scope and
results are in the subject notes:
[data preparation](reconstruction/product/TH04_PORTABLE_DATA_PREPARATION.md),
[audio fidelity](reconstruction/product/TH04_PORTABLE_AUDIO_FIDELITY.md),
[ending UI and invincibility](reconstruction/product/TH04_PORTABLE_UI_AND_INVINCIBILITY.md),
[rendering and frame delay](reconstruction/product/TH04_PORTABLE_RENDER_PERFORMANCE.md) and
[functional smoke test](reconstruction/product/TH04_WINDOWS_FUNCTIONAL_SMOKE.md).
Automated tests run muted; the manual launchers enable sound.

Input timing between the original and the ports is an open question with
different scenarios behind each figure; see
[the replay differential](reconstruction/product/TH04_REPLAY_DIFFERENTIAL.md)
before fitting IRQ delays.

## Retention and checks

Source and Git history replace old source capsules. Historical programs,
captures, cleanup journals and their recovery aliases are disposable; use
fresh output for the next comparison. Keep original inputs, active tools,
Ghidra projects, exact ledgers and complete comparison drivers. See
[retention](ANALYSIS_RETENTION.md) and [workflow](RE_WORKFLOW.md).

Default `python3 scripts/ci.py` is private-input-free and does not compile,
launch analyzers or regenerate documentation. Run affected exact/tool checks
separately. Build heavy jobs serially, headless and muted; preserve
game-specific writable state. `port/modern-64` is a separate branch; merge
`main` into it to keep the port in sync (last done on 2026-12-19).
