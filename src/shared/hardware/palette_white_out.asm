; Fade out to white, as master.lib's palette_white_out(speed). Far Pascal.

include src/shared/runtime/master_large.inc
    .data
extrn PaletteTone:word
    .code _TEXT
extrn PALETTE_SHOW:near
extrn VSYNC_WAIT:near

func PALETTE_WHITE_OUT  ; palette_white_out {
	mov	BX,SP
	push	SI
	push	DI
	@@speed	= (RETSIZE+0)*2
	mov	SI,SS:[BX+@@speed]

	mov	PaletteTone,100
	_call	VSYNC_WAIT
@@MLOOP:
	_call	PALETTE_SHOW
	mov	DI,SI
	cmp	DI,0
	jle	short @@SKIP
@@VWAIT:
	_call	VSYNC_WAIT
	dec	DI
	jnz	short @@VWAIT
@@SKIP:

	add	PaletteTone,6
	cmp	PaletteTone,200
	jl	short @@MLOOP

	mov	PaletteTone,200
	_call	PALETTE_SHOW
	pop	DI
	pop	SI
	ret	2
endfunc  ; }

end
