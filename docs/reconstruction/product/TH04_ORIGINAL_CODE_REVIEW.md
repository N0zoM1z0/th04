# Product code against the original, function by function

`scripts/compare_th04_original_code.py` searches every game function of the
DOS product in the original MAIN, OP and MAINE with fixed-up fields masked,
and then requires every checkable reference of a found function to name the
same original symbol. This note records the review of every game function it
did not find, the errors that review fixed, and why the rest still differ.

Every game function of MAIN, OP and MAINE is now found in its original,
including ZUN's shared code in `src/shared`, and no reference differs:

| Program | Found (`--source src`) | Not found |
| --- | ---: | ---: |
| MAIN | 668 | 0 |
| OP | 236 | 0 |
| MAINE | 206 | 0 |

master.lib's routines are its own code
([master.lib](TH04_MASTER_LIB_ASSEMBLY.md)). The last differences were the
product's deliberate deviations, its own segment layout and translation
units split differently from the original's; the sections below say how
each was resolved. With them, the routes and demos match the original
everywhere, MAINE's verdict slowdown figures included: they count frames
that overran a VSync, and the product now takes the original's time per
frame.

The data the found code references and the relocations match too: one byte
differs, and every relocation of MAIN (1136), OP (804) and MAINE (559) has
its counterpart in the original ([below](#data-and-relocations)).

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

## Deviations removed

The DOS product kept a few fixes and optimizations of its own. The exact
branch keeps the original's behaviour, so they are gone; the Windows port
keeps its own copies.

- `bullet_template_clip` no longer skips empty rings. On Easy, a Kurumi
  pattern can reduce a six-bullet ring to none and divide by zero there, as
  the original does (commit `659b106` had added the skip).
- `CLEAR_DWORDS` clears AX again, not EAX. The upper EAX bits that once
  reached it came from the product's own callers; with the original code the
  routes and demos give the original's bullets.
- The pellet renderers and the tiny sprite blitter lost their unrolled
  "native" paths; the pellet renderers are near again, in `TILE_TEXT` of
  `main_01`, as in the original.
- OP no longer frees its resident palette before `execl()`. The release
  was needed while the product's own `respal_create()` allocated the block
  elsewhere; master.lib's puts it below OP, and the demos start MAIN from OP
  as in the original.
- `pi_free()` is ZUN's macro again and leaves the slot pointer, so the next
  `pi_load()` into the slot frees that block once more
  ([note](TH04_NATIVE_PI_SLOT_LIFETIME_V1224.md)). OP no longer links
  `pi_put_quarter_8()`, which its original does not contain.

## Module composition and alignment

The remaining OP and MAINE differences were near calls between functions of
one original module, which the product had split or ordered differently,
and 00h bytes before switch tables. The findings, all compiler-observed with
TC4J:

- A near call inside one module has no fixup, so its displacement depends on
  every function between caller and callee. `src/op/main/menu.cpp` is now
  the original's module from `cfg_load()` to `main()`, `src/op/menu/selection.cpp`
  the one from `raise_bg_allocate_and_snap()` to `playchar_menu()`, both in
  the original's order (ReC98's `op_main.cpp` and `m_char.cpp`); MAINE's
  `verdict.cpp` follows the original's order too.
- `-a2` puts a 00h byte before a switch table that would start at an odd
  offset of the module. It is needed from `main_unput_and_put()` on in
  `menu.cpp`, before `zunsoft_animate()` and in `verdict.cpp`. It must not
  reach a structure definition: it pads the 3-byte RGB entries of
  `Palette8` to four bytes. TC4J fixes a structure's layout where it is
  defined, so `-a2` follows the structures.
- TC4J assigns a function to the code segment that is current at its first
  declaration. A forward declaration before `#pragma codeseg` put
  `raise_bg_free()` into the default segment, and TLINK then failed with a
  general error.
- The 90h between `egc_copy_rect_1_to_0_16()` and `egc_start_copy()`, which
  the original places in `SHARED` in that order, is ReC98's `#pragma
  codestring "\x90"`; neither `-a` nor `-a2` pads functions.

`scripts/compare_th04_original_code.py` also accepts byte-identical copies
without a deciding reference when the product has as many copies as the
original, such as the seg1/seg3 helpers of MAIN.

## Data and relocations

Function bytes are compared with every fixed-up field masked, so they cannot
show a far call that TLINK made near, or a different value in a table. The
script therefore also compares:

- the initialized data that found code references. Each DGROUP reference of
  a found function, and each near or far pointer inside data mapped that
  way, ties a product address to an original one; a piece runs to the next
  such place on both sides, so the two layouts may order their data
  differently. A field that names an indexed table's base outside its
  object, like `_bgm_play()`'s `note_dat - 130`, is no place of its own.
- the relocations, mapped into the original through the found code and data.

This found what the masked comparison could not:

| Program | Difference | Fix |
| --- | --- | --- |
| OP | Eight far calls to `snd_se_update()` were near: the product put it into the menus' segment | `SHARED`, as in the original |
| MAIN, MAINE | `game_init_main()` called `graph_400line()` near; both sat in `SHARED` | master.lib's `graph_400line` in `_TEXT` |
| MAIN | `vector2_between_plus()` called `iatan2()` near | master.lib's `iatan2` in `_TEXT` |
| MAIN | `super_wave_put()`'s work arrays were initialized data | `.data?`, as master.lib's `super_wave_put[bss]` |

Now 355 places (4,123 bytes) of OP data, 268 (1,938) of MAINE and 474 (6,300)
of MAIN match. The one byte left is the `90h` after `vsync_OldMask`: in the
originals master.lib's `EVEN` filled it with a NOP, and `BYTE_MASK` of the
next data module follows. TASM 5 does not write the fill at the end of a
segment, so the product's TLINK pads `00h`; writing the byte by hand would
be padding without a source, so it stays.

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
python3 scripts/compare_th04_original_code.py --build-dir .analysis/build/NEW \
  --source src th04/ M5A.CPP --output .analysis/build/NEW-original-code.json
```
