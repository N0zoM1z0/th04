# TH04 build roadmap

`main` is the DOS reconstruction: every MAIN, OP and MAINE game function is
byte-identical to its original, and the bundled demos and recorded routes
match the original ([handoff](RE_HANDOFF.md)). Portable work is on
`port/modern-64` ([status](PORTING_STATUS.md)). ReC98 implementations may be
extracted and adapted for local TH04 source and ABI ownership.

`python3 scripts/status.py` and [PROGRESS.md](PROGRESS.md) report the ledger
counts.

## Completion requirements

- Every product compiles/links from checked-in TH04 source and generated local
  inputs with the pinned Borland tools; no ReC98 source/header build dependency
  or historical master.lib is needed. The build still runs the tools through
  ReC98's `bin/msdos.exe` and reads MAIN's sprite BMPs from ReC98's
  `th02`/`th04` sprite folders.
- ZUN, OP, MAIN and MAINE work together in a disposable original-data image.
- Menu/setup, gameplay input and rendering, stages/bosses, sound, game-over,
  endings/staff roll and score/config persistence have recorded runtime checks.
- One documented build entrypoint produces all four deliverables, reports
  failures, and can be rerun from a clean output directory.
- CI and source dependency checks pass. Existing exact ledgers remain truthful;
  native behavior work never automatically promotes a historical unit to exact.

Keep new documentation short. Prefer fixes, executable probes and concise
handoff updates over versioned session narratives.
