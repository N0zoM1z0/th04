; Reset Palettes to the defaults, as master.lib's palette_init(). Far.

include src/shared/runtime/master_large.inc
    .data
extrn Palettes:byte
extrn PalettesInit:byte
extrn PaletteTone:word
    .code _TEXT
extrn PALETTE_SHOW:near

func PALETTE_INIT
	push	SI
	push	DI
	push	DS
	pop	ES
	mov	DI,offset Palettes
	mov	SI,offset PalettesInit
	mov	CX,48/2
	rep	movsw
	pop	DI
	pop	SI

	mov	AL,0
	out	6ah,AL  ; Digital mode
	mov	AL,04h  ; initialize digital palette
	out	0aeh,AL
	mov	AL,26h
	out	0ach,AL
	mov	AL,15h
	out	0aah,AL
	mov	AL,37h
	out	0a8h,AL

	mov	AL,1
	out	6ah,AL  ; Analog mode
	mov	PaletteTone,100
	_call	PALETTE_SHOW
	ret
endfunc

end
