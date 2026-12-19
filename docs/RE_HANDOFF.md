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

Product code was compared with the original in two ways:

- Every game function the code comparison does not find in the original
  was reviewed; the source errors found are fixed
  ([review](reconstruction/product/TH04_ORIGINAL_CODE_REVIEW.md)). Inline
  assembly in ReC98's form is accepted; the native build compiles the
  Mugetsu unit with the PC-98 IDE, as the replay does.
- Every library routine the game calls was run against the original in a
  CPU, in each program
  ([library differential](reconstruction/product/TH04_LIBRARY_DIFFERENTIAL.md)).
  The PF archive layer, the beeper driver and OP's resident palette are
  now ports of the original routines.
- Every master.lib assembly routine is byte-identical to the original in
  MAIN, OP and MAINE, and each program links only the master.lib members its
  original contains ([master.lib assembly](reconstruction/product/TH04_MASTER_LIB_ASSEMBLY.md)).
  The three programs use the same master.lib.

Known remaining differences:

- MAINE's verdict screen shows different slowdown figures. They count MAIN
  frames that took longer than one VSync in emulated time, and the product's
  code takes other cycles than the original's; which frames overrun has not
  been traced.
- master.lib's heap, palette, super sprite, gaiji, PF archive, beeper and
  PI routines are still C rewrites, with five small assembly interfaces
  (`cdg_load`'s ES reload, `pf_int21`, `smem_abi`, `planar_blit`,
  `bgm_timer`) that change with them.
- Deliberate `TH04P` fixes, listed in the review: `pi_free` clears its slot,
  OP frees the resident palette before `execl`, an Easy-mode division by
  zero is avoided, `CLEAR_DWORDS` clears all of EAX, and the tiny sprite
  blitter has a faster path.
- 16 MAIN, 26 OP and 9 MAINE game functions are not byte-identical, for the
  reasons recorded in the review (product interfaces and layout).

Useful next steps: replace the C rewrites of master.lib with its assembly
(the second phase of the master.lib work); trace which frames overrun for
the verdict figures.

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
game-specific writable state. Root `main` and `port/modern-64` are separate
worktrees.
