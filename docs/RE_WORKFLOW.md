# Working on TH04

> Current workflow: follow the **Highest priority** section in `AGENTS.md`.
> Prefer affected exact comparisons and useful Markdown knowledge. Ordinary
> notes do not require full CI, native replay or document-hash/pin refreshes.
> Older broad validation instructions apply only when their impact is relevant.


Function recovery is complete for MAIN, OP and MAINE: keep every function
byte-identical to the original and compare behaviour on the recorded routes
and demos. See [current handoff](RE_HANDOFF.md) and
[comparison handoff](reconstruction/product/TH04_REPLAY_DIFFERENTIAL.md);
the portable port's TODO is in [PORTING_STATUS.md](PORTING_STATUS.md).
Resume semantic changes for a reproduced differential or concrete portable
owner. Adapt necessary ReC98 shared implementation into
local TH04 source; preserve functional ABI and hardware behavior.

## Start

```sh
git status --short
python3 scripts/preflight.py
python3 scripts/status.py
```

Read [RE_HANDOFF.md](RE_HANDOFF.md) for current blockers and build commands.
For raw target/database work, run `python3 scripts/ghidra.py ARTIFACT check`
before using its observations. Pinned targets identify the supplied Japanese
copy; provenance remains `candidate-local-attested`.

## Implement and build

- Work on one coherent runtime or build problem. Prefer code and executable
  checks to additional narrative documents.
- Keep source under `src/main`, `src/op`, `src/maine`, `src/zun` or shared TH04
  subsystems. Eliminate external source/header dependencies as they migrate.
- Respect near/far calls, Pascal stack cleanup, DGROUP, register ABIs, segment
  groups and 64 KiB bounds. Successful TLINK output alone does not verify them.
- Run only one Borland/Wine build at a time. Worktrees and generated code/data
  belong below ignored `.analysis/`; never change pinned executable bytes.
- `python3 scripts/build.py` builds the four products from checked-in source,
  linking master.lib's own assembly modules from `src/shared/` like library
  members (`scripts/lib/product_link.py`), and publishes them only after every
  requested build succeeds. It holds a global lock, so only one product build
  runs at a time.
  Build success and runtime acceptance remain separate.
- Use `--only main` and the verified C++ cache for bounded MAIN ASM iterations.
  Finish a source migration with a fresh build before calling it complete.
- Inline assembly in ReC98's form is accepted (decision of 2026-12-18): ZUN's
  `asm { loop ... }`, `REP STOSD` with register pseudo-variables, `outport2`,
  and one-instruction `asm` for register moves whose direction bit TC4J's code
  generator cannot select. Use it only where the original's instruction
  cannot be written in C, keep the rest of the function in C, and say why
  next to it. Copied target bytes, `__emit__` byte arrays for whole bodies
  and post-build patches remain excluded.

## Run

`prepare_product_hdi.py` installs build outputs into a copy of the pinned
original-data image. The normal route is GAME.BAT, through ZUN and OP into
MAIN and later MAINE. Directly launching MAINE omits resident setup.

Use recorded input and state checkpoints to validate gameplay progression,
resources, sound and saves. Instrumentation changes timing/layout, so compare
with an uninstrumented build. A screenshot or one marker is a bounded result.
Keep original data and the prepared source image unchanged.

## Historical exact acceptance

The CSV ledgers and [ORACLES.md](ORACLES.md) retain the exact reconstruction
contract. Upstream source, native build success and runtime observations never
promote a historical unit to exact. Only invoke the strict matching workflow
when an exact claim is explicitly in scope; preserve deferred nonexact states.

## Finish

Run the affected comparison or component checks. Documentation needs a diff
review; tool changes need relevant positive and negative cases and a small real
smoke. Exact source changes require complete owned bytes and relocations.

```sh
python3 scripts/ci.py
git diff --check
```

Delete disposable output after the checks. Keep current inputs, source, useful
conclusions and any genuinely difficult unresolved compiler context. Do not
archive old output just because a document mentions it. Follow
[the retention policy](ANALYSIS_RETENTION.md).

Update the concise handoff when facts, blockers or next steps change. Use
natural Markdown for useful knowledge. Commit messages are plain imperative subjects without prefixes or trailers.
