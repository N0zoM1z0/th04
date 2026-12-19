; Read one byte from a buffered file, refilling the buffer, as master.lib's
; bgetc(bf). Far Pascal; returns the byte or EOF.

include src/shared/runtime/master_large.inc
include src/shared/formats/pf.inc
    .data
    .code _TEXT
extrn BFILL:near

func BGETC  ; bgetc() {
	push	BP
	mov	BP,SP

  ;arg	bf:word
	bf	= (RETSIZE+1)*2

	mov	ES,[BP+bf]

	cmp	ES:[b_left],0
	jz	short @@_fill
	dec	ES:[b_left]
	mov	BX,ES:[b_pos]
	inc	ES:[b_pos]
	mov	AL,ES:[b_buff][BX]
	clr	AH
	pop	BP
	ret	(1)*2

@@_fill:
	push	ES
	_call	BFILL

	pop	BP
	ret	(1)*2
endfunc  ; }

end
