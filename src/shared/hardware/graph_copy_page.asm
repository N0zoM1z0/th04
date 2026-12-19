; Copy the other graphics page to the given one through the EGC, as
; master.lib's graph_copy_page(to_page). Far Pascal; returns 1, or 0 without
; memory for the line buffer.

include src/shared/runtime/master_large.inc
extrn SMEM_RELEASE:far
extrn SMEM_WGET:far
    .data
extrn graph_VramWords:word
    .code _TEXT

APAGE equ 0a6h

  ; copy a plane
  ; in:
  ;	BX = from seg
  ;	DX = to seg
  ;	CX = word number of vram size
  ;	dflag = 0
  ; break:
  ;	BX <-> DX
  ;	SI,DI,DS,ES
copy_plane proc near
	xor	AL,1
	out	APAGE,AL
	mov	DS,BX
	mov	ES,DX
	xor	DI,DI
	mov	SI,DI
	rep	movsw
	mov	CX,DI
	shr	CX,1
	xchg	BX,DX
	ret
copy_plane endp

func GRAPH_COPY_PAGE  ; graph_copy_page() {
	xor	DX,DX
	mov	CX,graph_VramWords
	mov	BX,CX
	shl	BX,1
	push	BX
	call	SMEM_WGET
	xchg	AX,DX
	jc	short @@ERROR

	xor	AL,AL  ; GRCG OFF
	out	7ch,AL

	G_TO_PAGE = RETSIZE * 2
	mov	BX,SP
	mov	AX,SS:[BX+G_TO_PAGE]
	and	AL,1

	push	SI
	push	DI
	push	DS

	mov	BX,0a800H
	call	copy_plane  ; from
	call	copy_plane  ; to

	mov	BX,0b000H
	call	copy_plane  ; from
	call	copy_plane  ; to

	mov	BX,0b800H
	call	copy_plane  ; from
	call	copy_plane  ; to

	mov	BX,0e000H
	call	copy_plane  ; from
	call	copy_plane  ; to

@@OWARI:
	pop	DS
	pop	DI
	pop	SI

	push	DX
	call	SMEM_RELEASE
	mov	AX,1

@@ERROR:
	ret	2
endfunc  ; }

end
