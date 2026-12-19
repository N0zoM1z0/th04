; Seek in a buffered file, as master.lib's bseek(bf, offset). Far Pascal.

include src/shared/runtime/master_large.inc
include src/shared/formats/pf.inc
    .data
    .code _TEXT

func BSEEK  ; bseek() {
	push	BP
	mov	BP,SP

  ;arg	bf:word,ofst:dword
	bf	= (RETSIZE+3)*2
	ofst	= (RETSIZE+1)*2

	mov	ES,[BP+bf]

	mov	AX,ES:[b_left]
	mov	DX,[BP+ofst]
	mov	CX,[BP+ofst+2]
	or	CX,CX
	jnz	short @@_outbuf
	cmp	DX,AX
	ja	short @@_outbuf

@@_inbuf:
	sub	ES:[b_left],DX
	add	ES:[b_pos],DX
	clr	AX
	pop	BP
	ret	(3)*2
	EVEN

@@_outbuf:
	mov	BX,ES:[b_hdl]
	sub	DX,AX
	sbb	CX,0

	msdos	MoveFilePointer,1

	sbb	AX,AX  ; mov AX,carry
	mov	ES:[b_left],AX
	pop	BP
	ret	(3)*2
endfunc  ; }

end
