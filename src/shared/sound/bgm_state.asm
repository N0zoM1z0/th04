; State of master.lib's beeper driver (bgm[data], bgm[bss] and
; bgm_timerhook[data]): note frequency counts, length counts per note
; value, the global state, three parts and the sound effects.

include src/shared/runtime/master_large.inc
include src/shared/sound/bgm.inc

    .data
public note_dat, lcount, glb, _bgm_glb, intdiv
; Timer counts of the notes C to B, with sharps, in three rows.
note_dat	dw	22344, 19904, 37592, 33496, 29832, 28168, 25080, UNDF
		dw	21096, UNDF , 35488, 31608, UNDF , 26568, 23656, UNDF
		dw	23656, 21096, UNDF , 35488, 31608, UNDF , 26568, UNDF
; Length counts of note values 1 to 64.
lcount		dw	64, 32, 32, 16, 16, 16, 16,  8
		dw	 8,  8,  8,  8,  8,  8,  8,  4
		dw	 4,  4,  4,  4,  4,  4,  4,  4
		dw	 4,  4,  4,  4,  4,  4,  4,  2
		dw	 2,  2,  2,  2,  2,  2,  2,  2
		dw	 2,  2,  2,  2,  2,  2,  2,  2
		dw	 2,  2,  2,  2,  2,  2,  2,  2
		dw	 2,  2,  2,  2,  2,  2,  2,  1
_bgm_glb	label	word
glb		SGLB	<>
intdiv		dw	1	; timer interrupts per driver step

    .data?
public timerorg, part, _bgm_part, esound, _bgm_esound
timerorg	dd	?	; previous timer vector
_bgm_part	label	word
part		SPART	PMAX dup(<>)
_bgm_esound	label	word
esound		SESOUND	SMAX dup(<>)

end
