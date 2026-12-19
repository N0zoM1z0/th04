; Start the graphics screen in 640x400 16 colors, as master.lib's
; graph_start(). Far; shows the palette and the graphics layer, clears the
; access page and resets the palette to the defaults.

include src/shared/runtime/master_large.inc
    .data
extrn PaletteTone:word
    .code _TEXT
extrn GRAPH_400LINE:near
extrn GRAPH_CLEAR:near
extrn GRAPH_SHOW:near
extrn PALETTE_INIT:near
extrn PALETTE_SHOW:near

func GRAPH_START
	mov	AL,41h
	out	6Ah,AL  ; mode flipflop2

	mov	PaletteTone,0
	_call	PALETTE_SHOW

	mov	AL,0
	out	0a4h,AL  ; show page
	out	0a6h,AL  ; access page

	_call	GRAPH_SHOW
	_call	GRAPH_400LINE
	_call	GRAPH_CLEAR
	_call	PALETTE_INIT
	ret
endfunc

end
