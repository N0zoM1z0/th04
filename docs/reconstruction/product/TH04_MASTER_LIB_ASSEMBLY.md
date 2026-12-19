# master.lib against each program's original

MAIN, OP and MAINE now link master.lib's own code, byte-identical to the
originals. `scripts/compare_th04_original_code.py` finds every master.lib
routine of the product in its program's original with fixed-up fields
masked, and every reference names the same original symbol. Each program
links only the master.lib members its original contains. No C rewrite of
master.lib is left.

## The programs do not use different master.lib versions

The three originals contain the same code for every master.lib routine they
share; their instruction sequences differ only in addresses. Where
`config/th04_function_boundaries.csv` gives MAIN another size, as for
`graph_scrollup()` and `file_read()`, the boundary is wrong, not the code.
An earlier note said OP and MAINE link a newer master.lib; that was mistaken.

What differed were the product's own implementations:

- assembly with other ABIs or code: near entries, inlined `dos_axdx()` and
  `file_flush()` calls, saved registers, loops for master.lib's unrolled
  writes, 8086 shifts for its 186 ones, several modules in one object, and
  a separate VSync implementation;
- C rewrites of the heap, palette, VSync wait, EGC, `graph_start()`, page
  copy, packed-pixel output, PI loader, gaiji, sprites, `irand()`, the PF
  archive layer, the beeper driver and OP's resident palette and polygon
  routines, with assembly interfaces to them.

## How the sources follow master.lib

Each source is one master.lib large-model module, ported from ReC98's
`libs/master.lib` and checked against the originals. ReC98 assembles all of
master.lib in one file; here every module is its own object, so the calls
between modules are written as master.lib's separate modules make them:

- `_call` is `PUSH CS` and a near call; `master_large.inc` defines it so,
  and the callee is declared near;
- `nopcall` is a far call declared outside every segment, which TLINK
  relaxes to `NOP; PUSH CS; CALL`; a far external declared inside the code
  segment instead makes TASM emit a 4-byte call;
- a `jmp` to a far routine of another module is a near jump;
- a module ending in `EVEN` pads with 90h, while TLINK pads between modules
  with 00h. The comparison includes this padding.

`master_large.inc` also has master.lib's `func`, `retfunc` and helper macros
and its error codes; `super.inc`, `bgm.inc`, `clip.inc`, `pf.inc` and
`pi.inc` hold its structures. Data private to a module stays in it; shared
data is in `*_state.asm` modules that follow master.lib's `[data]` and
`[bss]` members. ZUN's `pfopen()` (from TH03) is ported the same way.

ReC98 writes two jumps of `get_machine_98()` and `get_machine_at()` as raw
bytes (`db 0E9h, ...`) that only reach `get_machine_dosbox()` in its own
layout. The bytes equal the original's, so the comparison accepts them, but
in the product the jump from `get_machine_at()` landed in `irand()`. The
bundled demos found it as one extra `irand()` call; both are now
`jmp GET_MACHINE_DOSBOX`. A scan of every module's last instruction found no
other fall-through into the next module.

The near branches that ZUN.COM uses are unchanged; its flat image stays
`78986f2c…`.

## Linking each program's members

TLINK took master.lib from a library, so a program contains only the
members something references. `scripts/lib/product_link.py` links the
product's master.lib modules the same way: the assembly of `src/shared`,
except ZUN's own shared modules, links only when another linked object
references it. The link receipts list the unreferenced members. A member
can therefore sit next to the code it replaces until that code is removed.

A few objects are still excluded by name because the original does not
contain them: MAIN's unused far `dos_puts2`, ZUN's `bgimager`,
`graph_putsa_fx`, PI and background code and `snd_delay_until_measure()` in
MAIN, `cdg_put_noalpha_8()` in MAINE, `game_init_main()` in OP, and
`game_init_op()` in MAIN and MAINE, which call `game_init_main()`. The original MAIN, OP and MAINE contain no master.lib
version text, so `graph_state.asm` declares `_Master_Version` only for
ZUN.COM.

Tools changed with the link:

- `audit_th04_dos_pi.py` expects the receipt's objects minus its
  unreferenced members;
- `audit_th04_native_irq_vectors.py` audits the renderers its MAP contains,
  recognizes vector installation through `dos_setvect()`, and checks
  master.lib's `pfint21` hook; the beeper's timer vector is a relocated far
  pointer and needs no CS check;
- `lib/link_model.py` accepts `_bgm_play()`'s `note_dat[BX - 'A' * 2]`,
  whose field names `note_dat - 130`, as a table base;
- `capture_th04_pi_route.py` no longer takes the end pointer `esound+128`,
  which in the original names the next variable, for a second object.

## Quirks kept

- `ems_enablepageframe()` addresses its argument through BP instead of SP
  and so reads `[BP+4]` of its caller's frame. The product had corrected it.
- `cdg_load_all()` no longer reloads ES after `cdg_free()`: master.lib's
  `hmem_free()` preserves it, which the product's C heap did not.

## Still different

Only game code: the MAIN, OP and MAINE functions reviewed in
[the code review](TH04_ORIGINAL_CODE_REVIEW.md).

## Verification

Build `p2-full2` (MAIN `e7bbe83c…`, OP `a381d471…`, MAINE `67065666…`;
ZUN.COM unchanged at `d6043dce…`), which an uncached cold build reproduces
byte for byte:

| Check | Result |
| --- | --- |
| Original code, default sources | MAIN 509, OP 65, MAINE 40 found; 17, 14 and 9 game functions not found; no reference differs |
| Original code, `--source src` | every assembly routine found in OP and MAINE; MAIN's six not found are game code (`CLEAR_DWORDS`, the tiny sprites and the ambiguous seg1/seg3 copies) |
| CPU library comparison | 97 of 97 tests same |
| PI audits (shift, interleave, reverse) | pass; MAIN 12,797, OP 3,331 and MAINE 2,866 references |
| OP and MAINE call ABI and MZ audits, IRQ vector audit, VSync probe | pass |
| MAIN exact unit replay | 265 of 265 units equal in raw bytes, map and relocations |
| Four bundled demos | identical to the original, 15,984 rows |
| Good-ending route | identical to the original |
| Normal, Extra and Marisa routes | identical to the product before and to the original in every MAIN row and every MAINE row up to the last screen, which shows the timing-dependent slowdown rate ([position independence](TH04_DOS_POSITION_INDEPENDENCE.md)) |

## Replay

```sh
python3 scripts/build.py --output-dir .analysis/build/NEW
python3 scripts/compare_th04_original_code.py --build-dir .analysis/build/NEW --source src
python3 scripts/compare_th04_original_code.py --build-dir .analysis/build/NEW
python3 scripts/probes/check_th04_library.py --build-dir .analysis/build/NEW
for layout in "shift 16 32 48" "interleave 3 7 11" "reverse 16 32 48"; do set -- $layout
  python3 scripts/audit_th04_dos_pi.py --baseline .analysis/build/NEW \
    --output-dir .analysis/build/NEW-pi-$1 --layout $1 --padding $2 $3 $4
done
python3 scripts/probes/probe_th04_native_vsync_runtime.py --output-dir .analysis/reconstruction/probes/NEW-vsync
python3 scripts/replay_th04_main_exact_units.py --run-id NEW
```

The OP and MAINE call ABI and MZ audits take the link receipts from
`build.json`; routes and demos are replayed as in
[position independence](TH04_DOS_POSITION_INDEPENDENCE.md).
