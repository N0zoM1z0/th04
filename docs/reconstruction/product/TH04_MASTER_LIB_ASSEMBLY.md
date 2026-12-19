# master.lib assembly against each program's original

The product's master.lib assembly now matches the originals byte for byte in
MAIN, OP and MAINE. `scripts/compare_th04_original_code.py` finds every
master.lib routine the product writes in assembly in that program's original,
with fixed-up fields masked, and every reference names the same original
symbol. Each program links only the members its original contains. The C
rewrites of master.lib (heap, palette, super sprites, gaiji, PF archive,
beeper driver, PI) and five small assembly interfaces to them are the second
phase.

## The programs do not use different master.lib versions

The three originals contain the same code for every master.lib routine they
share. Their instruction sequences are identical apart from addresses. Where
`config/th04_function_boundaries.csv` gives MAIN another size, as for
`graph_scrollup()` and `file_read()`, the boundary is wrong, not the code.
The earlier note that OP and MAINE link a newer master.lib was mistaken.

The differences were the product's own rewrites, in all three programs:

- near ABIs and inlined helpers (calls of `dos_axdx()`, `dos_ropen()`,
  `file_flush()`, `dos_filesize()` and `dos_setvect()` replaced by inline DOS
  calls);
- other code for the same behaviour: saved registers, loops instead of
  master.lib's unrolled writes, 8086 shifts where master.lib uses 186 ones;
- several master.lib modules in one object (`text_control`, `joystick`,
  `display_control`, `ems_large`), so a program linked all or none of them;
- a separate VSync implementation with its own state and names;
- `SHARED` instead of `_TEXT`, and an explicit far call in `_call`.

## How the sources follow master.lib

Each file is one master.lib large-model module with master.lib's
instructions, its far procedures in `_TEXT`, and its calls:

- `_call` is `PUSH CS` and a near call; `master_large.inc` now defines it
  that way, and the callee is declared near;
- master.lib's `nopcall` is a far call to a routine in the same segment, which
  TLINK turns into `NOP; PUSH CS; CALL`;
- a call to a far procedure of the same module assembles as `PUSH CS; CALL`.

A module that ends with `EVEN` pads with 90h; TLINK pads between modules with
00h. The comparison includes trailing padding, so each module ends as its
master.lib source does. The near branches that ZUN.COM uses are unchanged;
its flat image stays `78986f2c…`.

New or split modules: `dos_filesize`, `dos_keyclear`, `dos_setvect`,
`file_exist` (moved from `runtime/`), `gdc_outpw`, `graph_extmode`,
`graph_show`, `graph_hide`, `grcg_setcolor` (with `grcg_off`), `key_beep`,
`text_clear`, `text_escape` (master.lib's txesc), `js_start`, `js_sense`,
`js_end`, `sound_io`, `vsync`, the nine `ems_*` modules, and `grc_setclip`,
`text_fillca`, `text_putca`, `super_convert_tiny` without their `_large`
names. State lives in `js_state`, `text_state` and `vsync_state`.
`vsync_wait.cpp` now reads master.lib's `vsync_OldMask`.

MAIN's `super_zoom()` and `grcg_boxfill()` are in `_TEXT` with the GRCG
routines they call. `super_clean()` stays in `SHARED`, next to the C
`super_cancel_pat()` it calls; both are found in the original.

## Linking each program's members

TLINK took master.lib members from a library, so a program contains only the
members it references. The link scripts now exclude, per program, the objects
its original does not contain:

| Excluded from | Objects |
| --- | --- |
| MAIN, OP, MAINE | `dos_free`, `dos_maxfree`, `resdata`, shared `dos_puts2`, `master_version` (ZUN.COM only) |
| MAIN | `key_beep`, `text_escape`, `graph_show`, `bgimager`, `graph_putsa_fx`, `grcg_byteboxfill_x`, MAIN's own `dos_puts2`, `game_init_op.cpp`, `graph_start.cpp` |
| OP | `file_size`, `dos_filesize`, `graph_hide`, `graph_scrollup`, `gdc_outpw`, the EMS modules, `super_roll_put*`, `grc_setclip`, `super_convert_tiny`, `text_fillca`, `text_putca`, `game_init_main.cpp` |
| MAINE | `key_beep`, `text_escape`, `cdg_put_noalpha_8`, the same MAIN-only modules as OP, `game_init_op.cpp`, `graph_start.cpp` |

MAIN and MAINE call `game_init_main()`, and OP calls `game_init_op()`; the
other initializer was linked but unused, and it pulled in the key-beep, text
and `graph_start()` members. The original MAIN, OP and MAINE contain no
master.lib version text, so `graph_state.asm` declares `_Master_Version` only
for ZUN.COM.

`audit_th04_native_irq_vectors.py` now audits the self-modifying renderers
its MAP contains and recognizes master.lib's vector installation through
`dos_setvect()`. The MAINE call audit no longer expects `graph_start()`.

## Quirks kept

- `ems_enablepageframe()` addresses its argument through BP instead of SP and
  so reads `[BP+4]` of its caller's frame. The product had corrected this.
- `vsync_start()` reads the extended graphics mode through
  `graph_extmode()`; `vsync_end()` restores the vectors through
  `dos_setvect()`, which also reads the current vector.
- The product's large-model `dos_ropen()` changed DS without restoring it;
  no program called it.

## Still different

| Object | Programs | Why |
| --- | --- | --- |
| `cdg_load.asm` | all | `cdg_load_all()` reloads ES after `cdg_free()` because the C heap may change it; master.lib's `hmem_free()` keeps it. The call distance in `cdg_load_single()` follows. |
| `pf_int21.asm` | all | Interface of the C PF archive port. |
| `smem_abi.asm` | all | Interface of the C heap. |
| `planar_blit.asm` | all | Helpers of the C `super_put()` and `graph_copy_page()`. |
| `bgm_timer.asm` | all | Timer interface of the C beeper driver port. |

They change with the C rewrites in the second phase. MAIN's other
non-matching assembly is game code reviewed in
[the code review](TH04_ORIGINAL_CODE_REVIEW.md).

## Verification

All on a cold build whose four programs equal the cached build byte for
byte (MAIN `ef02789b…`, OP `4528a5e7…`, MAINE `23b0f10e…`, ZUN.COM
`d6043dce…`, unchanged):

| Check | Result |
| --- | --- |
| Shared assembly found in the original | MAIN 51 of 61, OP 40 of 50, MAINE 38 of 48; the rest is the table above |
| References of found functions | 0 name another original symbol |
| Text not in the original | none new; `master_version` text gone from OP and MAINE |
| CPU differential, 97 tests | all give the original's results; result file unchanged |
| OP and MAINE call ABI and MZ audits | pass |
| PI audit, shift, interleave and reverse | every reference matches its fixup in all three programs |
| VSync probe under MS-DOS Player | `VSYNC_PASS` |
| Normal, Extra and Marisa routes | equal to the product before the change in every row and saved file |
| Good Ending route | equal to the original |
| Four bundled demos | equal to the original in input, score and RNG |

The three long routes differ from the original only in MAINE screens, at the
same samples and with the same pictures as before the change; the handoff
attributes these to the verdict's slowdown figures
([handoff](../../RE_HANDOFF.md)). The MAIN exact
units have none of the changed files as inputs, so their cold replay was not
repeated. Evidence rows: `ev-th04-dos-master-lib-*`.

## Replay

```sh
python3 scripts/build.py --output-dir .analysis/build/NEW
python3 scripts/compare_th04_original_code.py --build-dir .analysis/build/NEW --source src
python3 scripts/probes/check_th04_library.py --build-dir .analysis/build/NEW
for layout in "shift 16 32 48" "interleave 3 7 11" "reverse 16 32 48"; do set -- $layout
  python3 scripts/audit_th04_dos_pi.py --baseline .analysis/build/NEW \
    --output-dir .analysis/build/NEW-pi-$1 --layout $1 --padding $2 $3 $4
done
python3 scripts/probes/probe_th04_native_vsync_runtime.py --output-dir .analysis/reconstruction/probes/NEW-vsync
```

The audits of OP and MAINE take the link receipts from `build.json`; the
routes are replayed as in [position independence](TH04_DOS_POSITION_INDEPENDENCE.md).
