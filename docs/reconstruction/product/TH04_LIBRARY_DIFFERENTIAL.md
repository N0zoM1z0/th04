# Library routines against the original, in a CPU

The product rewrites master.lib and similar library routines in C or its own
assembly. Byte comparison cannot check them, so
`scripts/probes/check_th04_library.py` runs the original routine and the
product's replacement under Unicorn on the same inputs and compares what they
do: return registers, port I/O and BIOS/DOS calls in order, graphics VRAM with
GRCG emulation, text VRAM, files, the heap layout, and the state variables
afterwards. Each test puts the same logical state into both programs, using
the product's symbols and the original's addresses.

The original addresses come from the far calls in matched game code: a
matched caller holds the original's `segment:offset` of the callee at the
same position. Routines called only from other library code were found by
reading those callers or the library's own entry points.

OP and MAINE link a newer master.lib than MAIN. The product's assembly
rewrites reproduce MAIN's version, so they match MAIN byte for byte but
differ in OP and MAINE; every routine that OP or MAINE calls is tested
against that program's own copy.

## Differences found and fixed

| Routine | Program | Difference | Fix |
| --- | --- | --- | --- |
| `super_entry_bfnt` | all | The 9,216-byte work buffer was allocated before the first pattern; master.lib's `super_entry_at()` allocates it when the first pattern is registered, after that pattern's memory, and clears the size table. Heap addresses differed. | Same order |
| `gaiji_backup` | all | Each CG RAM row was read right half first; the original reads the left half first. | Same order |
| `graph_pack_put_8` | all | For a row starting left of the screen, master.lib adds the negative byte column times four to the source; the product skipped forward. | Original arithmetic |
| `graph_pack_put_8_noclip` | MAINE | The original stores R through the B segment at offset - 8000h, so from row 409 R and B swap. The game uses row 400. | Same store |
| `super_put_rect` | OP | It called `super_put()`, which no longer clips. | Port of master.lib's clipped path |
| `grcg_polygon_c` | OP | The product used its own edge formula; master.lib walks the edges with a 16-bit DDA. Music-room polygon edges differed. | Port of master.lib's algorithm |
| `pfstart`, `pfend` and the `INT 21h` hook | all | The product's C rewrite matched member names after a path, served a second member while one was open, failed seeks past the end, validated the header, freed the directory at `pfend()` and allocated other buffers. Heap layout and file results differed. | Port of master.lib's `pfint21`, ZUN's `pfopen` and the member and buffered-file readers |
| `bgm_init`, `bgm_read_sdata`, `bgm_finish` and the timer hook | all | The product's beeper driver parsed EFS data its own way, started over instead of appending, wrote different ports at start and end and freed in another order. | Port of master.lib's beeper driver (the effect path; PMD plays the music) |
| `respal_create/free` | OP | The product only allocated 4 paragraphs. The original first looks for an existing resident palette in the DOS memory chain, allocates it below the program (best fit, else last fit), marks it ownerless and tags it `pal98 grb`; its `respal_free` has an inverted test. | Port of master.lib's routines |
| `file_size` | MAINE | Without an open file the product returned -1 without asking DOS. | Asks DOS, as master.lib does |
| `DOS_PUTS2` | OP | A different far rewrite with the same output. | master.lib's far version; now byte-identical |

Run against the build before these fixes, the tests fail for every row but
`DOS_PUTS2`, whose output was already the original's.

Some master.lib quirks the ports keep: `pfopen` reports a missing member as
an unknown type (5) after seeking the archive; a seek from the end ignores
its offset; force-duplicate (DOS 46h) always fails while the hook is
installed; `pfend()` frees the directory only when a member is still open.
`bgm_read_sdata` treats any FFh byte as the end of the file, drops a number
directly before it and a sound without its terminating 0, ends a sound after
256 samples, and does not start a comment with a `;` that ends a number.

## Routines that match

97 tests, about 6,800 trials. In MAIN, OP and MAINE where each program calls
them: `irand`, `palette_show` (desktop and LCD), `vsync_wait` (port and
counter paths), the palette fades, `gaiji_putca/putsa`, the heap with random
allocation sequences, `super_entry_bfnt/cancel_pat/free` with every sprite
BFT and a heap probe afterwards, `gaiji_backup/restore/entry_bfnt`,
`egc_on/off/start`, `super_put`, `graph_copy_page` with both VRAM pages,
`grcg_setcolor`, `grcg_byteboxfill_x`, `vsync_start/end` with the installed
VSync and CRT handlers fired, `js_start/js_sense`, the file routines in
random open/read/seek/write/create/append sequences (OP and MAINE), the PF
archive layer on the real archives, the beeper driver with the real
`miko.efs` and synthetic EFS data, `graph_pi_free`, and the CDG loaders with
every CDG file. MAIN: `palette_entry_rgb`. OP: `pi_load` with every PI file,
`pi_put_8`, `pi_palette_apply`, `grcg_round_boxfill`, `grcg_polygon_c`,
`graph_gaiji_putc/puts`, `super_put_rect`, `graph_start`, the text cursor
and system line, `key_beep_on/off`, `frame_delay(_2)`, `respal_*` on random
DOS memory chains and `dos_puts2`. MAINE: `pi_put_8`, `pi_put_quarter_8`,
`graph_pack_put_8_noclip` and `graph_scrollup`.

A few differences are accepted because nothing can observe them:

- The value written to port 64h, which only re-arms the VSync interrupt.
- Registers a BIOS call does not read.
- DOS 35h vector reads before a vector is set (`dos_setvect`).
- The original `bgm_init` first calls master.lib's `get_machine()`, which
  queries the machine (`INT 10h` 0Fh, DOS 33h, `INT 2Fh` 1600h); on a PC-98
  its result selects the paths the product takes.
- A successful DOS close leaves AX undefined.
- DOS read chunking in the PI and BFT loaders, whose loaded results are
  compared instead.

## Not covered

`mem_assign` and `mem_assign_all` have no callers. In MAIN, the product's
assembly rewrites are byte-identical to the original, and the remaining
not-found MAIN functions are covered above or are game code reviewed in
[the code review](TH04_ORIGINAL_CODE_REVIEW.md). The product has no
`get_machine()`.

## Harness notes

- Unicorn does not perform `INT`: the emulated DOS sets results in the
  registers and execution continues after the instruction. A chained DOS
  call returns through `RETF 2` so that DOS's carry flag survives.
- Writing memory from a memory hook, or resuming emulation in the middle of
  a call, later misroutes a far return. Code and port hooks may change
  memory; the VSync counter ticks from a code hook, and the two VRAM pages
  are swapped in the port hook.
- Installed interrupt handlers are called directly with an IRET frame.
- The emulated DOS keeps an optional MCB chain (allocation strategies,
  splitting, merging) for `respal`, and files that keep their contents
  after close.
- Unicorn stops silently at the instruction limit; the harness reports a
  call that did not return.

## Replay

```sh
python3 scripts/probes/check_th04_library.py --build-dir .analysis/build/pi-base \
  --output .analysis/build/library-diff.json
```
