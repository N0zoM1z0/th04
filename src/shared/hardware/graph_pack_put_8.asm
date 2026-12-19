; Draw one row of 4-bit packed pixels, clipped, as master.lib's
; graph_pack_put_8(x, y, linepat, len). Far Pascal; x is a multiple of 8.

include src/shared/runtime/master_large.inc
    .data
extrn ClipYH:word
extrn ClipYT:word
extrn ClipYT_seg:word
extrn RotTbl:dword
    .code _TEXT

	SCREEN_XBYTE equ 80

USE_GRCG = 0
USE_TABLE = 1

ROTATE	macro	wreg,lh,ll
	rept	2
	rol	wreg,1
	RCL	DH,1
	rol	wreg,1
	RCL	DL,1
	rol	wreg,1
	RCL	lh,1
	rol	wreg,1
	RCL	ll,1
	endm
endm
GC_MODEREG equ 7ch
GC_TILEREG equ 7eh


MRETURN macro
	pop	DI
	pop	SI
	pop	BP
	ret	5*2
	EVEN
endm

retfunc GRPPPUT8_CLIPOUT
	MRETURN
endfunc

func GRAPH_PACK_PUT_8  ; graph_pack_put_8() {
	push	BP
	mov	BP,SP
	push	SI
	push	DI

	@@x	= (RETSIZE+5)*2
	@@y	= (RETSIZE+4)*2
	@@linepat	= (RETSIZE+2)*2
	@@len	= (RETSIZE+1)*2

	mov	AX,[BP+@@y]
	sub	AX,ClipYT
	cmp	AX,ClipYH
	ja	short GRPPPUT8_CLIPOUT

	mov	CX,[BP+@@len]
	sar	CX,3
	jle	short GRPPPUT8_CLIPOUT

	mov	SI,[BP+@@linepat]

	mov	DI,[BP+@@x]
	sar	DI,3
	jns	short @@XNORMAL
	add	CX,DI
	jle	short GRPPPUT8_CLIPOUT
	shl	DI,2
	add	SI,DI
	xor	DI,DI
@@XNORMAL:
	cmp	DI,SCREEN_XBYTE
	jge	short GRPPPUT8_CLIPOUT

	add	CX,DI
	cmp	CX,SCREEN_XBYTE
	jl	short @@RIGHTCLIPPED
	mov	CX,SCREEN_XBYTE
@@RIGHTCLIPPED:
	sub	CX,DI
	imul	AX,AX,SCREEN_XBYTE
	add	DI,AX  ; DI = draw address

IF USE_GRCG
	pushf
	CLI
	mov	AL,80h  ; GC_TDW
	out	GC_MODEREG,AL
	popf
ENDIF

	push	DS
	mov	ES,ClipYT_seg
	mov	DS,[BP+@@linepat+2]

	mov	BP,CX
	CLD
	EVEN
@@XLOOP:

IF USE_TABLE
	mov	CL,2

	mov	BL,[SI]
	mov	BH,0
	shl	BX,CL
	mov	AX,word ptr CS:RotTbl[BX]
	mov	DX,word ptr CS:RotTbl[BX+2]
	inc	SI
	REPT 3
	shl	AX,CL
	shl	DX,CL
	mov	BL,[SI]
	mov	BH,0
	shl	BX,CL
	or	AX,word ptr CS:RotTbl[BX]
	or	DX,word ptr CS:RotTbl[BX+2]
	inc	SI
	ENDM
ELSE
	mov	CX,2
@@LOOP8:
	lodsw
	ROTATE	AL,BH,BL
	ROTATE	AH,BH,BL
	loop	short @@LOOP8
	mov	AX,BX
ENDIF

IF USE_GRCG
	out	GC_TILEREG,AL
	mov	AL,AH
	out	GC_TILEREG,AL
	mov	AX,DX
	out	GC_TILEREG,AL
	mov	AL,AH
	out	GC_TILEREG,AL
	stosb
ELSE
	mov	ES:[DI],AL  ; 0a800h
	mov	BX,ES
	mov	ES:[DI+8000h],AH  ; 0b000h
	add	BH,10h
	mov	ES,BX
	mov	ES:[DI],DL  ; 0b800h
	add	BH,28h
	mov	ES,BX
	mov	ES:[DI],DH  ; 0e000h
	sub	BH,38h
	mov	ES,BX
	inc	DI
ENDIF

	dec	BP
	jnz	short @@XLOOP

	pop	DS

IF USE_GRCG
	mov	AL,0
	out	GC_MODEREG,AL
ENDIF
	MRETURN
endfunc  ; }

end
