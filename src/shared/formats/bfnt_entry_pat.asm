; Register the patterns of an open BFNT file as sprites, as master.lib's
; bfnt_entry_pat(handle, header, clear_color). Near helper of
; super_entry_bfnt().

include src/shared/runtime/master_large.inc
include src/shared/hardware/super.inc
    .data
    .code _TEXT
extrn SMEM_RELEASE:near
extrn SMEM_WGET:near
extrn SUPER_ENTRY_PAT:near

MRETURN macro
	pop	SI
	pop	DI
	pop	DS
	pop	BP
	ret	(2+DATASIZE)*2
	EVEN
	endm

retfunc BFTENTRY_INVAL
	push	DS
	mov	DS,CS:_DS_
	_call	SMEM_RELEASE
	mov	AX,InvalidData
BFTENTRY_FAULT:	MRETURN
endfunc

func BFNT_ENTRY_PAT  ; bfnt_entry_pat() {
	push	BP
	mov	BP,SP
	push	DS
	push	SI
	push	DI

	@@handle	= (RETSIZE+2+DATASIZE)*2
	@@header	= (RETSIZE+2)*2
	@@clear_color = (RETSIZE+1)*2

	mov	AX,[BP+@@clear_color]
	mov	CS:@@color,AX
	mov	CS:_DS_,DS
	mov	AX,[BP+@@handle]
	mov	CS:@@file_handle,AX
	_push	DS
	_lds	BX,[BP+@@header]
	mov	AX,(bfnt_header PTR [BX]).Xdots
	mov	CX,(bfnt_header PTR [BX]).Ydots
	mov	BP,(bfnt_header PTR [BX]).END_
	sub	BP,(bfnt_header PTR [BX]).START
	inc	BP  ; BP = pattern counter
	_pop	DS
	shr	AX,3
	mov	BYTE PTR CS:[@@xsize],AL
	mov	DH,AL
	mov	DL,CL
	mov	CS:@@patsize,DX
	mov	BYTE PTR CS:[@@ysize],CL
	mul	CX
	mov	CS:@@plane_size,AX
	shl	AX,2  ;pattern size (BRGI)
	mov	CS:@@read_byte,AX
	xchg	BX,AX
	push	BX
	_call	SMEM_WGET
	jc	short BFTENTRY_FAULT

	xchg	CX,AX  ;address backup
	push	BX
	_call	SMEM_WGET
	jc	short BFTENTRY_FAULT

	mov	ES,AX
	mov	DS,CX

@@NEXT_PATTERN:
	JMOV	CX,@@read_byte
	xor	DX,DX
	JMOV	BX,@@file_handle

	mov	AH,3fh
	int	21h  ;read handle
if LDATA
	jnb	@@NEXT_PATTERN_1
	jmp	BFTENTRY_INVAL
else
	jb	BFTENTRY_INVAL
endif
@@NEXT_PATTERN_1:
	cmp	AX,CX
	jz	@@NEXT_PATTERN_2
	jmp	BFTENTRY_INVAL
@@NEXT_PATTERN_2:
	xor	SI,SI
	JMOV	DX,@@plane_size

	xor	BX,BX

	mov	CH,11h  ;dummy
@@ysize		EQU	$-1

@@next_y:
	mov	CL,11h  ;dummy
@@xsize		EQU	$-1

@@next_x:
	push	CX
	push	DX
	push	BX
	lodsw
	mov	BX,AX
	lodsw
	mov	DX,AX  ; BL BH DL DH
	mov	DI,4
B2V_LOOP:
	rol	BL,1
	RCL	CH,1
	rol	BL,1
	RCL	CL,1
	rol	BL,1
	RCL	AH,1
	rol	BL,1
	RCL	AL,1

	rol	BL,1
	RCL	CH,1
	rol	BL,1
	RCL	CL,1
	rol	BL,1
	RCL	AH,1
	rol	BL,1
	RCL	AL,1

	mov	BL,BH
	mov	BH,DL
	mov	DL,DH

	dec	DI
	jnz	short B2V_LOOP

	pop	BX
	pop	DX

	mov	ES:[BX+DI],AL
	add	DI,DX
	mov	ES:[BX+DI],AH
	add	DI,DX
	mov	ES:[BX+DI],CL
	add	DI,DX
	mov	ES:[BX+DI],CH
	pop	CX

	inc	BX
	dec	CL
	jnz	short @@next_x

	dec	CH
	jnz	short @@next_y

	push	DS  ;DS = data segment
	JMOV	AX,_DS_

	mov	DS,AX

	JMOV	AX,@@patsize
	push	ES

	push	AX  ; patsize
	push	ES  ; seg addr
	xor	AX,AX
	push	AX  ;offset address
	JMOV	AX,@@color  ;clear_color
	push	AX
	_call	SUPER_ENTRY_PAT  ; (patsize, far addr, clear_color)

	pop	ES  ;resister load !!

	pop	DS
	jc	short @@ERROR
	dec	BP
	jz	short @@RETURN
	jmp	@@NEXT_PATTERN
	EVEN

@@ERROR:
	push	DS
	mov	DS,CS:_DS_
	mov	CX,AX
	push	ES
	_call	SMEM_RELEASE
	_call	SMEM_RELEASE
	mov	AX,CX
	stc
	MRETURN
@@RETURN:
	push	DS
	mov	DS,CS:_DS_
	push	ES
	_call	SMEM_RELEASE
	_call	SMEM_RELEASE
	mov	AX,NoError
	clc
	MRETURN
endfunc  ; }

end
