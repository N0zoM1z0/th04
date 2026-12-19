; Write one gaiji with an attribute to the text screen, as master.lib's
; gaiji_putca(x, y, chr, atrb). Far Pascal.

include src/shared/runtime/master_large.inc
    .data
extrn TextVramSeg:word
    .code _TEXT

func GAIJI_PUTCA
	mov	DX,BP  ; push BP
	mov	BP,SP

	mov	CX,DI  ; push DI

	@@x	= (RETSIZE+3)*2
	@@y	= (RETSIZE+2)*2
	@@chr	= (RETSIZE+1)*2
	@@atrb	= (RETSIZE+0)*2

	mov	AX,[BP + @@y]
	mov	DI,AX
	shl	AX,1
	shl	AX,1
	add	DI,AX
	shl	DI,1  ; DI = y * 10
	add	DI,TextVramSeg
	mov	ES,DI
	mov	DI,[BP + @@x]
	shl	DI,1

	mov	AH,[BP + @@chr]
	mov	AL,0
	rol	AX,1
	shr	AX,1
	adc	AX,56h

	mov	BX,[BP+@@atrb]

	mov	BP,DX  ; pop BP

	mov	ES:[DI+2000h],BX
	stosw
	or	AH,80h
	mov	ES:[DI+2000h],BX
	stosw

	mov	DI,CX  ; pop	DI
	ret	8
endfunc

end
