# Documentation map

Start with the smallest document that answers the current question. For a new
work session, read the handoff and only the focused note it links for that task.
The CSV ledgers remain authoritative when prose and generated reports disagree.

## Play and build

- [Portable data preparation](PREPARE_DATA.md) — original media, HDI creation, font and rhythm data.
- [Portable 64-bit](PORTABLE.md) — download, setup, controls and Windows/Linux builds.
- [PC-98 DOS build](https://github.com/N0zoM1z0/th04/blob/main/docs/DOS_BUILD.md) — DOS setup and launchers.
- [PC-98 hardware reuse](PC98_HARDWARE_REUSE.md) — fixes, measured performance, replay tools and claim limits.
- [Portable port status and TODO](PORTING_STATUS.md) — status of the x64 port, whose source is on `port/modern-64`.
- [Script catalog](../scripts/README.md) — all tools grouped by task.
- [Private artifact retention](ANALYSIS_RETENTION.md) — protected tools/cache/input and archive recovery.

## Continue reconstruction

- [Current handoff](RE_HANDOFF.md) — present state, blockers, and next action.
- [Roadmap](RE_ROADMAP.md) — ordered non-MAIN reconstruction and control-plane work.
- [Progress](PROGRESS.md) — generated all-artifact function routing and MAIN exact-byte totals.
- [Boundary review](BOUNDARY_REVIEW.md) — generated all-artifact work queue.
- [Decoded function acceptance](reconstruction/packed/TH04_DECODED_FUNCTION_ACCEPTANCE_V508.md) — record of the retired OP/MAINE/ZUN decoded-function replays and the packed-file claim boundary.
- [Reconstruction evidence index](reconstruction/README.md) — focused notes
  grouped by artifact and technical surface.

## Rules and workflow

- [Architecture](ARCHITECTURE.md) — artifact ownership, address model, source
  layout, and private state.
- [Source layout](SOURCE_LAYOUT.md) — artifact and subsystem placement rules.
- [Reconstruction workflow](RE_WORKFLOW.md) — bounded work and promotion loop.
- [Oracle policy](ORACLES.md) — evidence layers and exact acceptance.
- [Knowledge base](KNOWLEDGE_BASE.md) — durable facts and negative results.

## Setup and operation

- [Toolchain](TOOLCHAIN.md) — Borland, TASM, and TLINK setup and attestation.
- [Ghidra](GHIDRA.md) — database setup and target-bound checks.
- [Runtime](RUNTIME.md) — DOSBox-X setup and runtime Oracle requirements.
- [Build matching](BUILD_MATCHING.md) — cold-build calibration and receipts.

## Background

- [Earlier README](README_HISTORY.md) — build notes and reconstruction milestones moved out of the landing page.
- [Reference analysis](REFERENCE_ANALYSIS.md) — lessons from adjacent
  reconstruction projects and the pinned ReC98 control.

`RE_HANDOFF.md` contains only live state. Focused notes retain replayable
evidence and failed approaches; they are an archive, not a reading queue.
Historical outcomes should enter the ledgers or an existing subject note
instead of accumulating in the handoff.
