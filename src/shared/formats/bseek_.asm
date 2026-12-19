; Seek in a buffered file relative to a base, as master.lib's
; bseek_(bf, offset, base). Far Pascal.

include src/shared/runtime/master_large.inc
include src/shared/formats/pf.inc
    .data
    .code _TEXT

func BSEEK_  ; bseek_() {
	push	BP
	mov	BP,SP

  ;arg	bf:word,ofst:dword,whence:word
	bf	= (RETSIZE+4)*2
	ofst	= (RETSIZE+2)*2
	whence	= (RETSIZE+1)*2

	mov	ES,[BP+bf]
	mov	BX,0
	xchg	ES:[b_left],BX

	mov	AL,[BP+whence]
	mov	DX,[BP+ofst]
	mov	CX,[BP+ofst+2]
	cmp	AL,1
	jne	short @@ABSOLUTE_ADR
	sub	DX,BX
	sbb	CX,0
@@ABSOLUTE_ADR:
	mov	BX,ES:[b_hdl]
	msdos	MoveFilePointer

	sbb	AX,AX
	pop	BP
	ret	(4)*2
endfunc  ; }

end
