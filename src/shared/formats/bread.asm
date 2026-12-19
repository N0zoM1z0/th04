; Read bytes from a buffered file, as master.lib's bread(buf, size, bf). Far
; Pascal; returns the bytes read.

include src/shared/runtime/master_large.inc
include src/shared/formats/pf.inc
    .data
    .code _TEXT
extrn BGETC:near

func BREAD  ; bread() {
	push	BP
	mov	BP,SP
	push	SI
	push	DI

  ;arg	buf:dataptr,siz:word,bf:word
	buf	= (RETSIZE+3)*2
	siz	= (RETSIZE+2)*2
	bf	= (RETSIZE+1)*2

	mov	DI,[BP+buf]
	mov	SI,[BP+siz]
	cmp	SI,0
	jle	short @@_return

@@_loop:	push	word ptr [BP+bf]
	_call	BGETC

	inc	AH
	jz	short @@_return
	s_mov	[DI],AL
	_mov	ES,[BP+buf+2]
	_mov	ES:[DI],AL
	inc	DI
	dec	SI
	jnz	short @@_loop

@@_return:
	mov	AX,DI
	sub	AX,[BP+buf]

	pop	DI
	pop	SI
	pop	BP
	ret	(2+DATASIZE)*2
endfunc  ; }

end
