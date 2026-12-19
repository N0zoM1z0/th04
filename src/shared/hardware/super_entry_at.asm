; Register a pattern in heap memory as sprite num, as master.lib's
; super_entry_at(num, patsize, patseg). Far Pascal; the first call allocates
; the work buffer.

include src/shared/runtime/master_large.inc
include src/shared/hardware/super.inc
    .data
extrn mem_AllocID:word
extrn super_buffer:word
extrn super_patdata:word
extrn super_patnum:word
extrn super_patsize:word
    .code _TEXT
extrn HMEM_ALLOC:near
extrn HMEM_FREE:near

BUFFER_SIZE equ (16+2)*128*4

func SUPER_ENTRY_AT  ; super_entry_at() {
	push	BP
	mov	BP,SP
	push	BX

	CLD

	num	= (RETSIZE+3)*2
	patsize	= (RETSIZE+2)*2
	patseg	= (RETSIZE+1)*2

	mov	BX,[BP+num]
	cmp	BX,MAXPAT
	cmc
	mov	AX,GeneralFailure
	jc	short EXIT

	cmp	super_buffer,0
	jne	short DO_ENTRY

	mov	mem_AllocID,MEMID_super
	push	BUFFER_SIZE/16
	_call	HMEM_ALLOC
	mov	super_buffer,AX
	mov	AX,InsufficientMemory
	jc	short EXIT

	push	ES
	push	CX
	push	DI

	push	DS
	pop	ES
	xor	AX,AX
	mov	DI,offset super_patsize
	mov	CX,MAXPAT
	rep	stosw

	pop	DI
	pop	CX
	pop	ES

DO_ENTRY:
	mov	AX,BX
	shl	BX,1

	cmp	AX,super_patnum
	jae	short ADDING

OVERWRITING:
	cmp	super_patsize[BX],0
	je	short GO

	push	super_patdata[BX]
	_call	HMEM_FREE
	jmp	short GO

ADDING:
	inc	AX
	mov	super_patnum,AX

GO:
	mov	AX,[BP+patsize]
	mov	super_patsize[BX],AX
	mov	AX,[BP+patseg]
	mov	super_patdata[BX],AX
	xor	AX,AX  ; clc, NoError

EXIT:
	pop	BX
	pop	BP
	ret	6
	EVEN
endfunc  ; }

end
