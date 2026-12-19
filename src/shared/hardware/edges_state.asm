; Word masks of the pixels left and right of a VRAM word column, as
; master.lib's edges[data]: NOT EDGES[n] keeps the left n pixels and
; EDGES[n+1] the pixels from n on.

.8086

_TEXT segment word public 'CODE' use16
_TEXT ends

_DATA segment word public 'DATA' use16
public EDGES
EDGES		dw	0000000000000000b	; left: (NOT [EDGES+n*2])
		dw	0000000010000000b	; right: ([EDGES+2+n*2])
		dw	0000000011000000b
		dw	0000000011100000b
		dw	0000000011110000b
		dw	0000000011111000b
		dw	0000000011111100b
		dw	0000000011111110b
		dw	0000000011111111b
		dw	1000000011111111b
		dw	1100000011111111b
		dw	1110000011111111b
		dw	1111000011111111b
		dw	1111100011111111b
		dw	1111110011111111b
		dw	1111111011111111b
		dw	1111111111111111b
_DATA ends

DGROUP group _DATA
end
