# Library routines against the original, in a CPU

The product rewrites master.lib and similar library routines in C. Byte
comparison cannot check them, so `scripts/probes/check_th04_library.py` runs
the original routine and the product's replacement under Unicorn on the same
inputs and compares what they do: return registers, port I/O in order,
graphics VRAM with GRCG emulation, text VRAM, and the state variables
afterwards. Each test puts the same logical state into both programs, using
the product's symbols and the original's addresses read from its code.

The original addresses come from the far calls in matched game code: a
matched caller holds the original's `segment:offset` of the callee at the
same position. Routines called only from other library code were found by
reading those callers.

## Differences found and fixed

| Routine | Program | Difference | Fix |
| --- | --- | --- | --- |
| `super_entry_bfnt` | MAIN | The 9,216-byte work buffer was allocated before the first pattern; master.lib's `super_entry_at()` allocates it when the first pattern is registered, after that pattern's memory, and clears the size table. Heap addresses differed. | Same order |
| `gaiji_backup` | all | Each CG RAM row was read right half first; the original reads the left half first (the stored layout was already right). | Same order |
| `graph_pack_put_8` | all | For a row starting left of the screen, master.lib adds the negative byte column times four to the source, so the row starts with bytes from before it. The product skipped forward to the logically right pixels. | Original arithmetic |
| `graph_pack_put_8_noclip` | MAINE | The original stores R through the B segment at offset - 8000h, so past offset 7FFFh (rows 409 and below) R and B swap. Not reached by the game, which uses row 400. | Same store |
| `super_put_rect` | OP | It called `super_put()`, which no longer clips; master.lib's version clips against the clip rectangle. | Port of master.lib's clipped path |
| `grcg_polygon_c` | OP | The product filled scanlines with its own edge formula; master.lib walks the edges with its own 16-bit DDA (`make_linework`, `draw_trapezoid`). Edge pixels differed in most music-room polygons. | Port of master.lib's algorithm |

Run against the build before these fixes, the same tests fail for each of
them.

## Routines that match

Over 2,000 trials in 31 tests: `irand`; `palette_show` on the desktop and
LCD paths; `vsync_wait`; the four palette fades; `gaiji_putca/putsa`; the
heap (`mem_assign_dos`, `mem_unassign`, `hmem_allocbyte`, `hmem_free`) with
random allocation sequences; `super_entry_bfnt`, `super_cancel_pat` and
`super_free` with every sprite BFT; `palette_entry_rgb` with every RGB file
and a missing one; `gaiji_backup/restore/entry_bfnt`; `egc_on/off/start`;
OP's `pi_load` with every PI file (the whole decoded image), `pi_put_8` and
`pi_palette_apply`; MAINE's `pi_put_8` and `pi_put_quarter_8`; OP's
`grcg_round_boxfill`, `grcg_polygon_c`, `graph_gaiji_putc/puts` and
`super_put_rect`; MAINE's `graph_pack_put_8_noclip`; and `graph_copy_page`
in OP and MAINE with both VRAM pages modelled. `super_put` has its own probe
(`check_th04_super_put.py`).

Where only the order of DOS calls differs (the product reads a file in
smaller pieces, or the PI decoder reads its header before allocating), the
test compares the loaded result instead.

## Not covered

The beep sound driver (`bgm_*`, used only in beep sound mode), the PF
archive hooks, `mem_assign(_all)`, `graph_start`, `palette_init`,
`game_init_*`, OP's `respal_*`, `frame_delay(_2)` and EGC rectangle copy,
and the product's small assembly rewrites (file I/O, text control, VSync
interrupt, joystick). The whole-game routes exercise all of them; none has a
per-input test. The interrupt-counter path of `vsync_wait` was compared by
reading.

## Harness notes

- Unicorn does not perform `INT`: the emulated DOS sets results in the
  registers and execution continues after the instruction.
- Writing memory from a memory hook, or resuming emulation in the middle of
  a call, later misroutes a far return. Port hooks may change VRAM, which
  holds no code; that is how the two VRAM pages are modelled.
- Unicorn stops silently at the instruction limit; the harness reports a
  call that did not return.
- The product's `VRAM_PLANE_*` pointers are set as the game's startup sets
  them.

## Replay

```sh
python3 scripts/probes/check_th04_library.py --build-dir .analysis/build/pi-base \
  --output .analysis/build/library-diff.json
```
