; Register one pattern from memory as the next sprite, as master.lib's
; super_entry_pat(patsize, image, clear_color). Far Pascal.

include src/shared/runtime/master_large.inc
include src/shared/hardware/super.inc
    .data
extrn mem_AllocID:word
extrn super_patnum:word
    .code _TEXT
extrn HMEM_ALLOCBYTE:near
extrn HMEM_FREE:near
extrn SUPER_ENTRY_AT:near

MRETURN	macro
	pop	DI
	pop	SI
	pop	BP
	ret	8
	EVEN
	endm

retfunc ENTRY_AT_ERROR
	push	AX
	push	ES
	_call	HMEM_FREE
	pop	AX
	jmp	short ERROR_EXIT
endfunc

retfunc SUPERPAT_NO_MEMORY
	mov	AX,InsufficientMemory

ERROR_EXIT label near
	stc
	MRETURN
endfunc

func SUPER_ENTRY_PAT  ; super_entry_pat() {
	push	BP
	mov	BP,SP
	push	SI
	push	DI

	patsize		= (RETSIZE+4)*2
	image_addr	= (RETSIZE+2)*2
	clear_color	= (RETSIZE+1)*2

	mov	DI,super_patnum
	shl	DI,1  ;integer size
	mov	AX,[BP+patsize]
	mov	DX,AX
	mul	AH
	mov	BX,AX  ; BX = plane size
	shl	AX,2
	add	AX,BX
	mov	mem_AllocID,MEMID_super
	push	AX
	_call	HMEM_ALLOCBYTE  ; allocate (plane size * 5) bytes
	jc	short SUPERPAT_NO_MEMORY

	mov	ES,AX

	push	super_patnum
	push	DX  ; patsize
	push	AX
	_call	SUPER_ENTRY_AT
	jc	short ENTRY_AT_ERROR

	push	DS


	lds	SI,[BP+image_addr]
	mov	DI,BX
	mov	CX,BX
	shl	CX,1  ;4plane / word
	rep	movsw
	push	ES
	pop	DS


	mov	SI,BX
	mov	DX,[BP+clear_color]
	mov	DH,DL

	mov	CX,BX
	xor	DI,DI
	shr	DH,1
	jc	short BLUE_REV
	rep	movsb
	jmp	short RED
	EVEN
BLUE_REV:
	lodsb
	not	AL
	stosb
	loop	short BLUE_REV
	EVEN
RED:
  ; red
	mov	CX,BX
	xor	DI,DI
	shr	DH,1
	sbb	AH,AH
	EVEN
OR_RED:
	lodsb
	xor	AL,AH
	or	[DI],AL
	inc	DI
	loop	short OR_RED

  ; green
	mov	CX,BX
	xor	DI,DI
	shr	DH,1
	sbb	AH,AH
	EVEN
OR_GREEN:
	lodsb
	xor	AL,AH
	or	[DI],AL
	inc	DI
	loop	short OR_GREEN

  ; inten
	mov	CX,BX
	xor	DI,DI
	shr	DH,1
	sbb	AH,AH
	EVEN
OR_INTEN:
	lodsb
	xor	AL,AH
	or	[DI],AL
	inc	DI
	loop	short OR_INTEN


	test	DL,DL
	jz	short @@return

	mov	AH,4
	EVEN
CLEAR:
	xor	SI,SI
	mov	CX,BX
	EVEN
CLEAR_PLANE:
	lodsb
	and	[DI],AL
	inc	DI
	loop	short CLEAR_PLANE
	dec	AH
	jnz	short CLEAR
	EVEN

@@return:
	pop	DS
	mov	AX,super_patnum
	dec	AX
	MRETURN
endfunc  ; }

end
