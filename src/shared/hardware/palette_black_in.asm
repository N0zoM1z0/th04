; Fade in from black, as master.lib's palette_black_in(speed). Far Pascal.

include src/shared/runtime/master_large.inc
extrn PALETTE_SHOW:far
extrn VSYNC_WAIT:far
    .data
extrn PaletteTone:word
    .code _TEXT

func PALETTE_BLACK_IN  ; palette_black_in() {
	mov	BX,SP
	push	SI
	push	DI
	@@speed	= (RETSIZE+0)*2
	mov	SI,SS:[BX+@@speed]

	mov	PaletteTone,0
	call	VSYNC_WAIT
@@MLOOP:
	call	PALETTE_SHOW
	mov	DI,SI
	cmp	DI,0
	jle	short @@SKIP
@@VWAIT:
	call	VSYNC_WAIT
	dec	DI
	jnz	short @@VWAIT
@@SKIP:

	add	PaletteTone,6
	cmp	PaletteTone,100
	jl	short @@MLOOP

	mov	PaletteTone,100
	call	PALETTE_SHOW
	pop	DI
	pop	SI
	ret	2
endfunc  ; }

end
