; Write a string of gaiji with an attribute to the text screen, as
; master.lib's gaiji_putsa(x, y, str, atrb). Far Pascal.

include src/shared/runtime/master_large.inc
    .data
extrn TextVramSeg:word
    .code _TEXT

func GAIJI_PUTSA
	mov	DX,BP  ; push BP
	mov	BP,SP

	push	SI
	push	DI

	@@x	= (RETSIZE+2+DATASIZE)*2
	@@y	= (RETSIZE+1+DATASIZE)*2
	@@strp	= (RETSIZE+1)*2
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

	_push	DS
	_lds	SI,[BP+@@strp]
	mov	CX,DI
	mov	BX,[BP+@@atrb]

	mov	BP,DX  ; pop BP

	lodsb
	or	AL,AL
	je	short @@EXITLOOP
	EVEN
@@SLOOP:
	mov	AH,AL
	mov	AL,0
	rol	AX,1
	shr	AX,1
	adc	AL,56h
	stosw
	or	AH,80h
	stosw

	lodsb
	or	AL,AL
	jne	short @@SLOOP
@@EXITLOOP:

	xchg	CX,DI
	sub	CX,DI
	shr	CX,1
	mov	AX,BX  ; atrb
	add	DI,2000h
	rep	stosw

	_pop	DS
	pop	DI
	pop	SI
	ret	(3+datasize)*2
endfunc

end
