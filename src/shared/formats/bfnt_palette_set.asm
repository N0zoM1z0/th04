; Load the palette of an open BFNT file into Palettes, as master.lib's
; bfnt_palette_set(handle, header). Far Pascal.

include src/shared/runtime/master_large.inc
include src/shared/hardware/super.inc
    .data
extrn Palettes:byte
    .code _TEXT

func BFNT_PALETTE_SET
	push	BP
	mov	BP,SP
	@@handle	= (RETSIZE+1+DATASIZE)*2
	@@header	= (RETSIZE+1)*2

	_push	DS
	_lds	BX,[BP+@@header]
	test	[BX].bfnt_header.col,80h
	_pop	DS
	jz	short @@INVALID

@@file_ok:
	mov	AH,3fh
	mov	BX,[BP+@@handle]
	mov	CX,48
	mov	DX,offset Palettes
	int	21h  ;read handle
	jc	short @@INVALID

	mov	BX,DX
	mov	CX,1004h
@@PALLOOP:
	mov	DL,[BX]  ; b
	mov	AX,[BX+1]  ; r,g
	mov	[BX],AX  ; r,g
	mov	[BX+2],DL  ; b
	add	BX,3
	dec	CH
	jnz	short @@PALLOOP

	mov	AX,NoError
	jmp	short @@OWARI
@@INVALID:
	stc
	mov	AX,InvalidData
@@OWARI:
	pop	BP
	ret	(1+DATASIZE)*2
endfunc

end
