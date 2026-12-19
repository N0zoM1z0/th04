; Move a DOS file pointer, as master.lib's large-model dos_seek(handle, pos,
; mode). Far Pascal; returns the new position in DX:AX.

include src/shared/runtime/master_large.inc
    .data
    .code _TEXT

func DOS_SEEK
	push	BP
	mov	BP,SP
	@@fh	= (RETSIZE+4)*2
	@@offs	= (RETSIZE+2)*2
	@@mode	= (RETSIZE+1)*2

	mov	BX,[BP+@@fh]
	mov	DX,[BP+@@offs]
	mov	CX,[BP+@@offs+2]
	mov	AL,[BP+@@mode]
	mov	AH,42h
	int	21h
	jnc	short SUCCESS
	neg	AX  ; cy=1
	cwd
SUCCESS:
	pop	BP
	ret	8
endfunc

end
