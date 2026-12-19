; Refill the buffer of a buffered file, as master.lib's bfill(bf). Far
; Pascal; returns the first byte or EOF.

include src/shared/runtime/master_large.inc
include src/shared/formats/pf.inc
    .data
    .code _TEXT

func BFILL  ; bfill() {
	push	BP
	mov	BP,SP
	push	DS

  ;arg	bf:word
	@@bf	= (RETSIZE+1)*2

	mov	DS,[BP+@@bf]

	mov	BX,DS:[b_hdl]
	mov	CX,DS:[b_siz]
	lea	DX,DS:[b_buff]
	msdos	ReadHandle
	jc	short @@_error
	chk	AX
	jz	short @@_error

@@_getc:
	dec	AX
	mov	DS:[b_left],AX
	mov	DS:[b_pos],1
	mov	AL,DS:[b_buff]
	clr	AH

	pop	DS
	pop	BP
	ret	(1)*2

@@_error:
	clr	AX
	mov	DS:[b_left],AX
	dec	AX  ; mov	AX,EOF

	pop	DS
	pop	BP
	ret	(1)*2
endfunc  ; }

end
