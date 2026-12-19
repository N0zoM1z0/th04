; Read from a DOS file handle, as master.lib's large-model dos_read(handle,
; buf, len). Far Pascal; returns the bytes read or a negative error.

include src/shared/runtime/master_large.inc
    .data
    .code _TEXT

func DOS_READ
	push	BP
	mov	BP,SP
	@@fh	= (RETSIZE+4)*2
	@@buf	= (RETSIZE+2)*2
	@@len	= (RETSIZE+1)*2

	push	DS
	mov	BX,[BP+@@fh]
	lds	DX,[BP+@@buf]
	mov	CX,[BP+@@len]
	mov	AH,3fh
	int	21h
	pop	DS
	jnc	short @@SUCCESS
	neg	AX  ; cy=1
@@SUCCESS:
	pop	BP
	ret	8
endfunc

end
