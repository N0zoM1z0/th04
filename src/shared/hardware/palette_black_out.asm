; Fade out to black, as master.lib's palette_black_out(speed). Far Pascal.

include src/shared/runtime/master_large.inc
extrn PALETTE_SHOW:far
extrn VSYNC_WAIT:far
    .data
extrn PaletteTone:word
    .code _TEXT

func PALETTE_BLACK_OUT  ; palette_black_out() {
	mov	BX,SP
	push	SI
	push	DI
	@@speed	= (RETSIZE+0)*2
	mov	SI,SS:[BX+@@speed]

	mov	PaletteTone,100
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

	sub	PaletteTone,6
	jg	short @@MLOOP

	mov	PaletteTone,0
	call	PALETTE_SHOW
	pop	DI
	pop	SI
	ret	2
endfunc  ; }

end
