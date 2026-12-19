; Register all patterns of a BFNT file as sprites, as master.lib's
; super_entry_bfnt(fname). Far Pascal; returns the first pattern number or an
; error code.

include src/shared/runtime/master_large.inc
include src/shared/hardware/super.inc
    .data
header		bfnt_header	<>
    .code _TEXT
extrn BFNT_ENTRY_PAT:near
extrn BFNT_EXTEND_HEADER_ANALYSIS:near
extrn BFNT_HEADER_READ:near
extrn BFNT_PALETTE_SET:near
extrn FONTFILE_CLOSE:near
extrn FONTFILE_OPEN:near

MRETURN	macro
	pop	DI
	pop	SI
	pop	DS
	pop	BP
	ret	DATASIZE*2
	EVEN
	endm

func SUPER_ENTRY_BFNT
	push	BP
	mov	BP,SP
	push	DS
	push	SI
	push	DI

	@@file_name = (RETSIZE+1)*2

if LDATA
	push	word ptr [bp+@@file_name+2]
endif
	push	word ptr [BP+@@file_name]
	_call	FONTFILE_OPEN
	jc	short @@return

	mov	BX,AX  ;file handle
	mov	CX,offset header
	push	BX
	push	CX
	push	BX  ; handle
	_push	DS
	push	CX  ; header
	_call	BFNT_HEADER_READ  ; bfnt_header_read(handle, header)
	pop	CX
	pop	BX
	jc	short @@error

	mov	AL,header.col
	and	AL,7fh
	cmp	AL,3
	mov	AX,InvalidData
	jne	short @@error

	xor	SI,SI
	mov	AX,header.extSize
	or	AX,AX
	jz	short @@no_exthdr
	push	BX
	push	CX
	push	BX  ; handle
	_push	DS
	push	CX  ; header
	_call	BFNT_EXTEND_HEADER_ANALYSIS  ; (handle, header)
	pop	CX
	pop	BX
	mov	SI,AX  ; clear_color
	EVEN
@@no_exthdr:
	test	header.col,80h  ;palette table check
	jz	short @@palette_end
	push	BX
	push	CX

	push	BX  ; handle
	_push	DS
	push	CX  ; header
	_call	BFNT_PALETTE_SET  ; (handle, header)

	pop	CX
	pop	BX
	jc	short @@error
	EVEN
@@palette_end:
	push	BX

	push	BX  ; handle
	_push	DS
	push	CX  ; header
	push	SI  ; clear_color
	_call	BFNT_ENTRY_PAT  ; (handle, header, clear_color)

	pop	BX
	jc	short @@error

	push	BX
	_call	FONTFILE_CLOSE
	mov	AX,header.END_
	sub	AX,header.START
	inc	AX
	MRETURN

@@error:
	push	AX
	push	BX
	_call	FONTFILE_CLOSE
	pop	AX
	stc
@@return:
	MRETURN
endfunc

end
