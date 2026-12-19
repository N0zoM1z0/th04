; Load 16x16 patterns of a BFNT file into the gaiji, as master.lib's
; gaiji_entry_bfnt(fname). Far Pascal; returns NoError or an error code.

include src/shared/runtime/master_large.inc
include src/shared/hardware/super.inc
extrn BFNT_EXTEND_HEADER_SKIP:far
extrn BFNT_HEADER_READ:far
extrn FONTFILE_OPEN:far
extrn SMEM_RELEASE:far
extrn SMEM_WGET:far
    .data
bfnt_header2 dw 16,16,0,255
    .code _TEXT
extrn GAIJI_WRITE_ALL:near

GAIJISIZE = 256*2*16

func	GAIJI_ENTRY_BFNT  ; {
	push	BP
	mov	BP,SP
	push	SI
	push	DI
	sub	SP,BFNT_HEADER_SIZE

	@@filename = (RETSIZE+1)*2

if LDATA
	push	word ptr [BP+@@filename+2]
endif
	push	word ptr [BP+@@filename]
	call	FONTFILE_OPEN
	mov	BP,AX  ; BP = file handle
	mov	AX,0
	jc	short	@@E_OPEN

	mov	AX,GAIJISIZE
	push	AX
	call	SMEM_WGET
	mov	SI,AX
	mov	AX,0
	jc	short @@E_MEMORY

	mov	AX,SP
	push	BP
	_push	SS
	push	AX
	call	BFNT_HEADER_READ
	jc	short @@DAME

	mov	DI,SP
	push	SS
	pop	ES
	cmp	byte ptr ES:[DI+5],0  ; col
	jne	short @@DAME
	add	DI,8  ; Xdots
	push	SI
	mov	SI,offset bfnt_header2
	mov	CX,4
	repe	cmpsw
	pop	SI
	jne	short @@DAME

	mov	AX,SP
	push	BP
	_push	SS
	push	AX
	call	BFNT_EXTEND_HEADER_SKIP

	push	DS
	mov	DS,SI
	mov	BX,BP
	xor	DX,DX
	mov	CX,GAIJISIZE
	mov	AH,3fh
	int	21h
	pop	DS
	cmp	AX,GAIJISIZE
	jne	short @@DAME

	push	SI
	xor	AX,AX
	push	AX
	_call	GAIJI_WRITE_ALL

@@OK:
	mov	AX,1
	jmp	short @@OWARI
@@DAME:
	xor	AX,AX
@@OWARI:
	push	AX
	push	SI
	call	SMEM_RELEASE
	pop	AX

@@E_MEMORY:
	push	AX
	mov	BX,BP
	mov	AH,3eh
	int	21h
	pop	AX
@@E_OPEN:
	add	SP,BFNT_HEADER_SIZE
	pop	DI
	pop	SI
	pop	BP
	ret	DATASIZE*2
endfunc  ; }

end
