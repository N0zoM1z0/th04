# Product code against the original, function by function

`scripts/compare_th04_original_code.py` searches every game function of the
DOS product in the original MAIN, OP and MAINE with fixed-up fields masked,
and then requires every checkable reference of a found function to name the
same original symbol. This note records the review of every game function it
did not find, the errors that review fixed, and why the rest still differ.

| Program | Found before | Found now | Game functions still not found |
| --- | ---: | ---: | ---: |
| MAIN | 482 | 509 | 17 |
| OP | 46 | 65 | 14 |
| MAINE | 37 | 40 | 9 |

Four of the 17 in MAIN, the seg1/seg3 copies of the GRCG colour and motion
helpers, match byte for byte at two places but have no reference to choose
between them. master.lib's routines, including OP's resident-palette,
polygon and rectangle routines, are now its own code and found in every
program ([master.lib](TH04_MASTER_LIB_ASSEMBLY.md)); MAIN no longer links
ZUN's PI and background code, which its original does not contain. Of the
shared game code in `src/shared`, OP's `pi_load()`, `pi_free()` and
`pi_put_quarter_8()` and MAINE's `pi_load()` and `pi_free()` still differ,
for the reasons below. OP's `frame_delay()` is byte-identical but occurs
twice in the original, as `frame_delay()` and `frame_delay_2()`, with the
same reference.

## Method

A function can be missed for reasons that are not errors. The script now
accepts a function that matches at several places when all its references
fit one of them; four `*_free()` helpers, the two `RANDRING*_NEXT16_AND`, the
`gathers_add_dual` copies and similar functions differ only in their data
and were reported as missing before.

For each remaining function the review aligned the product's instructions
with the original's, treating every fixed-up product field as a wildcard,
and read the source of every difference. The scratch aligner is not kept;
the comparison script reports the result.

## Errors fixed

All were confirmed against the original and against ReC98's source for the
same code.

| Program | Function | Cause | Fix |
| --- | --- | --- | --- |
| MAIN | `script_param_read_number_first/second` | `<ctype.h>` masks are `int`; the original tests the table byte in memory | Byte masks from ReC98's `script.hpp` (`src/shared/formats/script_ctype.hpp`) |
| MAIN | `DIALOG_OP` | The STD update callbacks were placed after the box renderers | Original function order in `dialog.cpp` |
| MAIN | `scroll_subpixel_y_to_vram_seg3/always` | The product compiled a C rewrite instead of the exact body | Compile `scroll_y.inl` with `-k- -G` |
| OP, MAINE | menus, title, cutscene script | `grcg_off()` called master.lib; the original writes port 7Ch inline | ZUN's macros in `src/shared/hardware/grcg.hpp` |
| OP | `option_update_and_render` | Ring macros used `++v` in the condition and `>` for the `_ge_` form | ReC98's `clamp.hpp` macros |
| OP | `SHOTTYPE_TITLES_PUT` | Rank enum was byte-sized under `-b-`; title placement was an expression, not ZUN's switch | Shared `rank_t` with `_FORCE_INT16`; switch |
| OP | `setup_bgm_menu`, `setup_se_menu` | `setup_submenu` was rewritten as two helper functions | ZUN's macro and inline `window_animate` |
| OP | `polygons_update_and_render` | `polygon_init` was a function; counts were signed | ZUN's macro; unsigned counts |
| OP | EGC copy setup helper | It had a stack frame | `#pragma option -k-` |
| MAINE | `PIC_PUT_BOTH_MASKED` | Signed `% PI_MASK_COUNT` and an inline function for the EGC mask setup | `4u`, macro |
| MAINE | `SCRIPT_OP` shake | One call with a ternary argument | Two calls, as in the original |

The OP and MAINE rank constants now come from `src/shared/rank.hpp`, which
MAIN's `rank.hpp` includes.

## Remaining differences

**Product interfaces and layout.** PI images are passed by slot number;
the product links some callees into the caller's segment (`NOP; PUSH CS;
CALL` instead of a far call) or into another one (the pellet renderers
under `TH04P`). Many OP and MAINE functions differ only by these. MAIN's
`SUPER_CLEAN` and `SUPER_ZOOM` now match: they call through master.lib's
`_call` again ([master.lib assembly](TH04_MASTER_LIB_ASSEMBLY.md)). MAIN no
longer links the unused `DOS_PUTS2` and `game_init_op()`, which its original
does not contain.

**Documented product deviations.**

- `bullet_template_clip` skips empty rings under `TH04P`; on Easy the
  original would divide by zero in a Kurumi pattern (commit `659b106`). The
  six Easy/Normal/Hard wrappers and the two `*_RAW` functions differ only in
  the near-call distance this changes.
- `CLEAR_DWORDS` clears all of EAX under `TH04_LARGE_PRODUCT`.
- The tiny sprite blitter has a faster product path.
- OP frees its resident palette block before `execl` under `TH04P`, so that
  MAIN can load.
- `pi_free` clears its slot under `TH04P`. The original leaves the pointer,
  and the next `pi_load` into the slot frees that block again
  ([note](TH04_NATIVE_PI_SLOT_LIFETIME_V1224.md)).

## Inline assembly and the PC-98 IDE

Inline assembly in ReC98's form was accepted on 2026-12-18
([workflow](../../RE_WORKFLOW.md#implement-and-build)). With it:

- `playfield_checkerboard_grcg_tdw_update_and_render` uses ZUN's
  `asm { loop put_loop; }`.
- `carpet_lighting_put_new` is ReC98's inline-asm function. Six of its
  register-to-register instructions use the other direction bit in the
  original (`89 C6` for `MOV SI, AX`); TC4J's code generator never selects it,
  its inline assembler does, so those six are one-instruction `asm` blocks, as
  in `dialog_face_unput_8` and `snd_load`.
- `tiles_invalidate_reset/all` use `REP STOSD` with register pseudo-variables.
- MAINE `PIC_PUT_BOTH_MASKED` uses `outport2`, which loads AX before DX.

All four now match the original. The checkerboard (0xAE bytes) and carpet
(0x5A bytes) functions are exact as whole functions in the cold replay and own
their bytes in `units.csv`; the earlier fragment rows inside them are marked
superseded and their replay units are disabled.

The Mugetsu MAIN_033 unit is exact only with TC4J's PC-98 IDE. The native
MAIN build now compiles it with `scripts/compile_tc4j_pc98_ide.py` after
`scripts/lib/dos_short_tree.py` stages its include closure under 8.3 names
(the IDE cannot open `src/main/playfield/motion.hpp` or the long `.cpp`
names), and `_mugetsu_1812A` and `_mugetsu_1821E` match. The IDE names the
module `M5A.CPP`; the comparison script includes that name.

## Replay

```sh
python3 scripts/compare_th04_original_code.py --build-dir .analysis/build/pi-base \
  --output .analysis/build/original-code.json
```
