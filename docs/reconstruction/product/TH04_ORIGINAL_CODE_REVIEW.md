# Product code against the original, function by function

`scripts/compare_th04_original_code.py` searches every game function of the
DOS product in the original MAIN, OP and MAINE with fixed-up fields masked,
and then requires every checkable reference of a found function to name the
same original symbol. This note records the review of every game function it
did not find, the errors that review fixed, and why the rest still differ.

| Program | Found before | Found now | Game functions still not found |
| --- | ---: | ---: | ---: |
| MAIN | 482 | 502 | 28 |
| OP | 46 | 56 | 23 |
| MAINE | 37 | 39 | 10 |

The other 67 not-found MAIN functions are the product's own replacements
for master.lib (PI, palette, heap, gaiji, BGM, EGC); they were not reviewed
here.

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
CALL` instead of a far call) or into another one (`SUPER_CLEAN`,
`SUPER_ZOOM`, the pellet renderers under `TH04P`); `DOS_PUTS2` has the
product's far ABI. Many OP and MAINE functions differ only by these.

**Documented product deviations.**

- `bullet_template_clip` skips empty rings under `TH04P`; on Easy the
  original would divide by zero in a Kurumi pattern (commit `659b106`). The
  six Easy/Normal/Hard wrappers and the two `*_RAW` functions differ only in
  the near-call distance this changes.
- `CLEAR_DWORDS` clears all of EAX under `TH04_LARGE_PRODUCT`.
- The tiny sprite blitter has a faster product path.
- OP frees its resident palette block before `execl` under `TH04P`, so that
  MAIN can load.

**Exact in the replay, not in the native build.** The Mugetsu MAIN_033
translation unit is exact only when compiled by TC4J's PC-98 IDE, which the
replay runs (`compile_tc4j_pc98_ide.py`). The native build compiles it with
`tcc`, which differs in `_mugetsu_1812A` and `_mugetsu_1821E`. Running the IDE
on the native tree failed silently; it needs a staging step with 8.3 names
for headers such as `frame_delay.hpp`.

**Blocked by the inline-assembly rule.** The repository gives no credit to
source that uses inline machine code only to force an instruction
(`ev-th04-main-checkerboard-inline-asm-quarantine-v194`). These functions keep
a natural-C version that differs from the original:

- `playfield_checkerboard_grcg_tdw_update_and_render`: `LOOP` (5 bytes).
- `carpet_lighting_put_new`: written with inline asm in ReC98.
- `tiles_invalidate_reset/all`: ReC98 uses `REP STOSD` with register
  pseudo-variables; the product loops in C.
- MAINE `PIC_PUT_BOTH_MASKED`: ReC98's `outport2` loads AX before DX.

Whether these may use ReC98's form is a policy decision, not a
reconstruction question.

## Replay

```sh
python3 scripts/compare_th04_original_code.py --build-dir .analysis/build/pi-base \
  --output .analysis/build/original-code.json
```
