; Read and check the header of an open BFNT file, as master.lib's
; bfnt_header_read(handle, header). Far Pascal.

include src/shared/runtime/master_large.inc
include src/shared/hardware/super.inc
    .data
extrn BFNT_ID:byte
    .code _TEXT

func BFNT_HEADER_READ  ; {
	push	BP
	mov	BP,SP

	@@handle	   = (RETSIZE+1+DATASIZE)*2
	@@bfntheader = (RETSIZE+1)*2

	_push	DS
	_lds	DX,[BP+@@bfntheader]
	mov	BX,[BP+@@handle]

	mov	AH,3fh  ; DOS: READ HANDLE
	mov	CX,BFNT_HEADER_SIZE
	int	21h

	push	DS
	pop	ES
	_pop	DS

	sbb	CX,CX
	xor	AX,CX
	sub	AX,CX
	jc	short @@ILLEGAL

	push	SI
	push	DI
	mov	SI,offset BFNT_ID
	mov	DI,DX
	mov	CX,5
	repe	cmpsb
	pop	DI
	pop	SI

	jne	short @@INVALID
	mov	AX,NoError
	pop	BP
	ret	(DATASIZE+1)*2

@@INVALID:
	mov	AX,InvalidData
	stc
@@ILLEGAL:
	pop	BP
	ret	(DATASIZE+1)*2
endfunc  ; }

end
