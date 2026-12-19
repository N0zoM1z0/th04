; master.lib's clipping outcodes and their macro (clip.inc).

LEFT_OUT	EQU	0001b
RIGHT_OUT	EQU	0010b
YOKO_OUT	EQU	0011b	; horizontal
BOTTOM_OUT	EQU	0100b
TOP_OUT		EQU	1000b
TATE_OUT	EQU	1100b	; vertical

; ans = outcode of (x, y) against xl..xr and 0..yh. Destroys ans and the
; flags; ans starts as LEFT_OUT or BOTTOM_OUT.
GETOUTCODE macro ans,x,y,xl,xr,yh
	local OUT1,OUTEND
	cmp	xl,x
	jg	short OUT1
	xor	ans,YOKO_OUT
	cmp	x,xr
	jg	short OUT1
	xor	ans,RIGHT_OUT
OUT1:
	cmp	y,yh
	jg	short OUTEND
	xor	ans,TATE_OUT
	or	y,y
	js	short OUTEND
	xor	ans,TOP_OUT
OUTEND:
	ENDM
