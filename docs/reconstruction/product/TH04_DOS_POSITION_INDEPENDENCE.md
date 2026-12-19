# DOS position independence

The maintained DOS `MAIN.EXE`, `OP.EXE`, `MAINE.EXE` and `ZUN.COM` are
position independent by the four acceptance checks of TH08's
[position independence standard](https://github.com/N0zoM1z0/th08/blob/main/docs/POSITION_INDEPENDENCE.md):
references follow their symbols, shared storage keeps its identity, bulk
operations stay inside their owners, and the programs behave the same after
their code and data move. They also pass ReC98's source criterion
([scope](../../REFERENCE_ANALYSIS.md#th04-position-independence)).

The checks run on a cold build of the product sources with the pinned
Borland toolchain. The relinked programs were played through every stage,
the Extra Stage, the endings and score registration. They match the unmoved
build frame for frame. Against the original game, state, save files and
every MAIN screen are identical. The verdict's slowdown figures differed
until 2026-12-19; since the product runs the original's code throughout,
they match too ([code review](TH04_ORIGINAL_CODE_REVIEW.md)). These figures
also react to the observer: the original's last Marisa screen differs between
captures that recover its symbols from different reference builds, since
the reference decides which fields the observer logs. Capture the original
and the product with the same reference build.
Comparing with the original also found twelve reconstruction errors, now
fixed; they are listed [below](#reconstruction-errors-found).

## References follow their symbols

`scripts/lib/omf_link.py` reads every FIXUPP of the product objects, C0L and
the Borland library members that TLINK pulls in. `scripts/lib/link_model.py`
places each segment on its MAP contribution and computes the one correct
value of every fixed-up field from its symbol, addend and frame. The audit
compares that value with the linked image, in the original layout and in each
moved one. It does not compare one linked image with another.

| Program | References | Near/far transfers | Far pointers | MZ relocations |
| --- | ---: | ---: | ---: | ---: |
| MAIN | 12,764 | 1,512 | 1,102 | 1,180 |
| OP | 3,216 | 495 | 764 | 814 |
| MAINE | 2,783 | 350 | 620 | 670 |

The rest are 16-bit offsets: global data, jump tables, interrupt handlers,
patched-in code addresses, and the 40 near function pointers in
`shot_tables.asm`. In every layout:

- every field holds the address of its symbol plus addend;
- the MZ relocation table is exactly the set of segment fixups;
- every byte outside a fixup is unchanged;
- no addend leaves the module that defines its symbol;
- the near offsets into a code segment assume the CS frame that its far
  callers load. TLINK extends a group over segments placed between its
  members, so frames come from the MAP rather than from GRPDEF records;
- each layout's own negative controls fail: one stale value per reference
  class, and one missing relocation.

TLINK turns a far transfer inside one frame into `NOP; PUSH CS; CALL NEAR`
or `NOP; NOP; JMP NEAR`. The model checks those against the same target.

### Fields without a fixup

A literal address can only be in a field without a fixup. The audit lists
those that look like one in `review.json`. Every entry was reviewed:

- **Memory displacements** (39/34/28 in MAIN/OP/MAINE): the PSP (`[2]`,
  `[2Ch]`), the BIOS work area (`es:[500h]` to `es:[712h]`), the INT 60h/61h
  vectors, DOS memory-block headers, the EMS device header, text and
  graphics VRAM offsets, and `lea` arithmetic on coordinates. Nine in MAIN
  are switch-table bytes after a `ret`, decoded as instructions.
- **Immediates** equal to a DGROUP offset (24/13/12): coordinates such as
  `0x90`, VRAM offsets such as `3BB4h`, the 18,700-point boss HP, stage
  frame numbers, I/O ports such as `0A4h`, and DOS function numbers such as
  `3D02h`.
- **Initialized data words** equal to a DGROUP offset (29/15/68): sprite
  bitmaps, characters of file names and copyright strings, item-drop and
  sine tables, and the `graph_pack_put_8` colour table.
- **Borland runtime** members: exception and heap structure offsets. They
  were compiled before this program existed, so they cannot hold its
  addresses.

`scripts/audit_th04_pi_registers.py` follows immediates without a fixup
through registers to an address use. Of 243 such uses, 135 index a symbolic
base, because the using instruction's displacement has a fixup, and 25 are
1234h placeholders that a CS store patches first (19/3/3, as in the earlier
manual review). The other 83 load VRAM, BIOS, MCB or stack addresses, such
as `mov ax, 0A800h`.

## Shared storage and bulk operations

Matching the product code against the original executables (below) also
checks storage identity: every recovered original address must be one
product object. It found four pairs of names that the original uses for
one variable, but the reconstruction had split into separate storage. These
are now single objects; see the error list.

The 14 references whose addend reaches another public of the same module are
members of one structure, such as `_midboss+17` for the midboss phase and
`_bullets+11414` inside `_bullets16`. Two dependencies on order within a
module remain and are kept as single layout owners: `HUD_SCORE_PUT` reads
`_score` after `_hiscore`, and the random-ring readers read the cursor's low
byte after `_randring[255]`
([score check](../../REFERENCE_ANALYSIS.md#th04-position-independence),
[random ring](../main/TH04_MAIN_RANDRING_SEMANTICS_V1244.md)).

The nine `clear_dwords` calls in `stage_state_init()` each clear less than
or exactly their own object. The only read outside its owner found at run
time is original behaviour: TH04's `BGIMAGE_PUT_RECT_16` loops with `JNS`
and copies one row more than requested. When the staff roll restores a
rectangle that ends at row 399, it reads past the 32,000-byte background
plane into the next heap block header and writes it to row 400, which is
never displayed. The original game does the same; TH05 changed the loop to
`JNZ`. [Rectangle restore](../../../src/shared/hardware/bgimager.asm)

`EMS_EXIST` used `offset` of its device name relative to the SHARED segment,
while MAINE's far callers load the frame of the enclosing group. Nothing in
OP or MAINE calls it, and the original OP and MAINE contain no EMS code, so
it is now linked into MAIN only.

## Changed layouts

`scripts/audit_th04_dos_pi.py` first relinks each program unchanged and
requires the identical EXE and MAP. It then links one of three layouts:

- `shift` puts filler in front of the first module of each code segment and
  after the first definition of each DGROUP data segment;
- `interleave` puts filler after every module, INT3 in code and A5h in data,
  so that no two product modules stay adjacent;
- `reverse` links the product objects in reverse order behind empty segment
  definitions that keep the segment order.

The filler objects are written directly as OMF. The table gives the product
modules whose offset changed and those with a new neighbour.

| Layout | MAIN CODE / DATA / BSS | OP | MAINE |
| --- | --- | --- | --- |
| shift 16/32/48 | 288/66/56, neighbours 63/1/0 | 142/52/23, 24/1/0 | 115/34/18, 23/1/0 |
| interleave 3/7/11 | 287/66/56, neighbours 288/67/56 | 142/52/23, all | 115/34/18, all |
| reverse | 253/66/56, neighbours 259/67/56 | 142/52/23, 121/53/23 | 104/34/18, 98/35/18 |

The earlier audit used only the `shift` layout. It moves code and data but
keeps almost every module next to the same neighbour, so it could not detect
reads past the end of an object.

`scripts/build_th04_zun_pi.py` moves ZUN.COM's programs: filler after the
selector's message, after ONGCHK's DOS exit and after ZUNINIT's `start`, and
a filler object behind C0T in MEMCHK and RES_HUMA. The unchanged relink
reproduces the flat payload. All 615 references of the five programs are
checked as above; 26 of 27 ZUNINIT, 75 of 81 MEMCHK and 133 of 139 RES_HUMA
publics move, and the selector's directory moves behind it. The COMCSTM
header offsets that the outer stub reads are now named fields.

## Runtime

### Fixed routes through the whole game

`capture_th04_pi_route.py` replaces OP with a small program that seeds the
resident block and starts MAIN, or MAINE directly for an ending. A DOSBox-X
observer, `th04_route_observer.inl`, finds MAIN and MAINE by their entry
bytes. It gives every program the same input at the same logical points:

- at the gameplay loop boundary, a fixed movement and shot tape;
- at every return from `input_sense()`, a fixed pulse train that advances
  dialogue, the ending and name entry;
- and it clears `player_is_hit`, so that each route reaches its end.

Each frame it logs the stage frame, score, LCG and random ring state, player,
boss and midboss state, and a hash of each actor pool. Every fourth MAIN
frame and every MAINE input sample it also hashes text VRAM and both pages
of graphics rows 0 to 399. The bytes behind row 399 are hashed separately.
The run ends when GAME.BAT has removed the ZUN residents. For the original
programs, the symbol addresses are recovered by matching the product code,
with every fixed-up field masked, against the original images.

| Route | MAIN frames | MAINE samples | Moved layouts against the build | Original against the build |
| --- | ---: | ---: | --- | --- |
| Reimu A, Normal, Stages 1 to 6, Good Ending, registration | 84,893 | 2,170 | identical | identical except 8 verdict samples |
| Marisa A, Lunatic, Stages 1 to 6, ending, registration | 104,942 | 1,882 | identical | identical except 8 verdict samples |
| Marisa B, Extra Stage, Extra ending, registration | 43,348 | 170 | identical | identical except 16 verdict samples |
| Good Ending from MAINE, staff roll, verdict, registration | | 2,170 | identical | identical |
| Normal route with the moved ZUN.COM | 84,893 | 2,170 | identical, including the DOS screen after GAME.BAT removes the residents | |

"Identical" covers every logged field, every pool hash, every screen hash and
the final `GENSOU.SCR` and `MIKO.CFG`. The moved layouts are `interleave`
3/7/11 and `reverse`, which change the neighbour of every product module.

The verdict samples that differed show the slowdown rate and its total. They
count MAIN frames that took longer than one VSync in emulated time, and the
product's library code did not take the original's cycles. The difference
repeats exactly in a second run; a dump of the screen shows only those
figures and one line still being drawn.

An earlier build drew different screens near the end of Stage 6, when score
popups and sparks sit outside the playfield at x = 592. An instruction trace
of the VRAM writes found the original's master.lib `SUPER_PUT` at MAIN
`0000:2F54`, which OP and MAINE also contain. It does not clip: it computes
`y * 80 + x / 8` in 16 bits and adds 80 per row, so a sprite past the right
edge continues at the left edge of the next row, and one below row 399 writes
into the 768 bytes behind the screen. The product's `super_put` clipped such
sprites. It now addresses VRAM the same way, and a CPU test with GRCG
emulation gives the original's output for 400 random positions and sizes,
including off-screen ones.

Behind row 399 the moved layouts differ in MAINE only: the staff roll's
`BGIMAGE_PUT_RECT_16` read above copies a heap block header there, and that
value depends on where DOS loaded the program.

### Bundled demos

The demo observer boots GAME.BAT through the real ZUN and OP into all four
bundled demos and compares consumed input, score, RNG calls and player state
at every gameplay boundary. The `interleave` 3/7/11 and `reverse` builds match
the original game at all 15,984 gameplay and four terminal boundaries.

## Reconstruction errors found

The route comparisons and the code and data matching found these errors in
the maintained source. Each was confirmed against the original executable.

| Program | Error | Fix |
| --- | --- | --- |
| MAIN | Yuuka's Stage 6 mirror image was never shown. Its state and position were split from `_yuuka6_aux_state`/`_aux_pos`, which the update writes. Boss damage then differed. | One variable each |
| MAIN | `_player_miss_animation_frame` was separate storage; the original resets `_player_respawn_motion_time` at stage start. | Reset the real variable |
| MAIN | Reimu's afterimage flag was split from `_reimu_orbs_visible`, so the update never turned it off. | One variable |
| MAIN | The HUD rank table had no `EXTRA` row and showed the following bytes. | Added the fifth row |
| MAIN | The final-boss timeout bonus text had one extra full-width space. | Original text |
| MAINE | Ending pictures were drawn at x = 0 instead of 160. | `CUTSCENE_PIC_LEFT = 160` |
| OP | The six sound setup choices were stored double-encoded and showed garbage. | Original Shift-JIS bytes |
| OP, MAINE | Unused EMS code with an inconsistent CS frame was linked. | MAIN only, as in the original |
| MAIN, OP, MAINE | `super_put` clipped sprites off the screen; the original's does not. | Original addressing |
| MAIN | `CDG_PUT_PLANE_ROLL_8` computed the slot address with `MUL` instead of ReC98's `cdg_slot_offset` (`SHL 4`, `ADD`), which also removed an alignment byte. | Macro expansion |
| MAIN | The tile-mask code's GRCG-off sequence was reordered and used `XOR AL, AL`. | ReC98's `GRCG_SETMODE_CLOBBERING` order |
| MAIN | The three ending functions shared the game-over `'maine'` string; the original has one for each. | Three strings |

`scripts/compare_th04_original_code.py` searches each game function in the
original with fixed-up fields masked and compares the immediates of the
functions it does not find. For each function it finds, every fixed-up field
must also name the same symbol in the original: data references are compared
with the recovered DGROUP address, near and far code references with the
callee's original address. All 9,074 checkable references in MAIN, 427 in OP
and 294 in MAINE do. The functions it does not find are reviewed in
[a separate note](TH04_ORIGINAL_CODE_REVIEW.md). After these fixes the values
it still reports are product interfaces: PI images passed by slot number
instead of a header pointer, the C ports of library code, and the faster path
in the tiny sprite blitter. [A CPU comparison](TH04_LIBRARY_DIFFERENTIAL.md)
shows that they behave as the original does. It also
checks that every text in initialized data occurs in the original; only two
gaiji byte rows do not decode as text there.

The cold replay of all MAIN exact units now passes with raw bytes, MAP
extents and relocations (265 units since the checkerboard and carpet functions
became whole-function owners;
`python3 scripts/replay_th04_main_exact_units.py`).
It had not passed since commit `0b398a0`, which made several sources
self-contained for the native link. Besides the slot offset and GRCG-off
errors above, three replay inputs needed repair:

- `circle_core.asm` gave `word_25105/07/09` private BSS, which the ReC98
  scaffold already declares inside its main BSS block. Every later DGROUP
  address moved by 6 bytes. The private storage is now used only for the
  native product (`TH04_LARGE_PRODUCT`).
- `pointnum/lifecycle.asm` declared TH04's point-number structure itself.
  ReC98 includes that body from TH05 too, whose structure differs, so the
  scaffold build failed in TH05. The declarations stay in its context file.
- `bullet/update_prefix.inl` names the half-turn angle
  `BULLET_ANGLE_HALF_TURN`. A fragment entry may now map a named constant to
  the scaffold's literal; the replay checks the product header's definition
  first.

## Replay

```sh
python3 scripts/build.py --output-dir .analysis/build/pi-base
for layout in "shift 16 32 48" "interleave 3 7 11" "reverse 16 32 48"; do set -- $layout
  python3 scripts/audit_th04_dos_pi.py --baseline .analysis/build/pi-base \
    --output-dir .analysis/build/pi-$1-$2 --layout $1 --padding $2 $3 $4
done
python3 scripts/audit_th04_pi_registers.py --baseline .analysis/build/pi-base \
  --output .analysis/build/pi-registers.json
python3 scripts/build_th04_zun_pi.py --baseline .analysis/build/pi-base \
  --output-dir .analysis/build/pi-zun
python3 scripts/probes/build_th04_demo_emulator.py --observer route \
  --archive DOSBOX_X_ARCHIVE --output-dir .analysis/runtime/emulators/route-observer
python3 scripts/probes/capture_th04_pi_route.py --original --build-dir .analysis/build/pi-base \
  --emulator-receipt .analysis/runtime/emulators/route-observer/receipt.json \
  --output-dir .analysis/runtime/candidates/normal-original
python3 scripts/probes/capture_th04_pi_route.py --build-dir .analysis/build/pi-interleave-3 \
  --emulator-receipt .analysis/runtime/emulators/route-observer/receipt.json \
  --output-dir .analysis/runtime/candidates/normal-interleave-3
python3 scripts/probes/compare_th04_pi_route.py .analysis/runtime/candidates/normal-original \
  .analysis/runtime/candidates/normal-interleave-3
python3 scripts/probes/capture_th04_dos_demos.py --build-dir .analysis/build/pi-interleave-3 \
  --map .analysis/build/pi-interleave-3/main/source/obj/main-native.map \
  --emulator-receipt .analysis/runtime/emulators/demo-observer/receipt.json \
  --font-bmp FREECG98.BMP --demos 4 --output-dir .analysis/runtime/candidates/demo-interleave-3
python3 scripts/compare_th04_original_code.py --build-dir .analysis/build/pi-base
```

Routes take `--ending good|bad|extra|score` to start in MAINE and
`--stage 6 --rank 4` for the Extra Stage. `--dump m123,e45` writes the
complete VRAM and DGROUP at a MAIN frame or MAINE input sample. The DOSBox-X archive is
the one pinned in `build_th04_cpu_fault_emulator.py`; the original demos are
captured with `--original --build-dir .analysis/build/pi-base`. Run Wine and
DOSBox-X headless: `build.py` and the audit clear `DISPLAY`, and DOSBox-X uses
the dummy SDL video driver.
