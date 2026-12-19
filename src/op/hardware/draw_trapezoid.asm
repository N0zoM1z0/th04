; Fill one trapezoid between the edge walkers trapez_a and trapez_b with
; the GRCG, as master.lib's draw_trapezoid. Near helper of grcg_polygon_c().

include src/shared/runtime/master_large.inc
include src/shared/hardware/clip.inc
    .data
trapezoid_hmask dw 0ffffh
extrn ClipXL:word
extrn ClipXW:word
extrn ClipYB_adr:word
extrn EDGES:word
extrn trapez_a:word
extrn trapez_b:word
    .code _TEXT

PAGE 98,120
  ; gc_poly library - grcg - trapezoid - PC98V
  ; Subroutines:
  ;	draw_trapezoid
  ; Variables:
  ; Description:
  ; Binding Target:
  ;	asm routine
  ; Running Target:
  ;	NEC PC-9801 Normal mode
  ; Requiring Resources:
  ;	CPU: V30
  ;	GRAPHICS ACCELARATOR: GRAPHIC CHARGER
  ; Assembler:
  ;	TASM 3.0
  ;	OPTASM 1.6
  ; Notes:
  ; Author:
  ;	grc_setclip()
  ; Revision History:
  ;	92/3/21 Initial
  ;	93/ 5/29 [M0.18] .CONST->.DATA

koizoid_x	= 0
koizoid_dlx	= 2
koizoid_s	= 4
koizoid_d	= 6

  ;-------------------------------------------------------------------------
  ; IN:
  ; BREAKS:
  ;	AX,BX,CX,DX,SI,DI,flags
	public draw_trapezoid
draw_trapezoid	PROC NEAR
	mov	AX,ClipYB_adr
	mov	CS:[koizoid_yb_adr],AX
	mov	AX,[trapez_a+koizoid_d]
	mov	CS:[koizoid_trapez_a_d],AX
	mov	AX,[trapez_b+koizoid_d]
	mov	CS:[koizoid_trapez_b_d],AX

	mov	AX,[trapez_a+koizoid_dlx]
	mov	CS:[koizoid_trapez_a_dlx],AX
	mov	AX,[trapez_b+koizoid_dlx]
	mov	CS:[koizoid_trapez_b_dlx],AX

	mov	AX,ClipXL
	mov	CS:[koizoid_clipxl_1],AX
	mov	CS:[koizoid_clipxl_2],AX
	mov	AX,ClipXW
	mov	CS:[koizoid_clipxw_1],AX

	jmp	short $+2

	push	BP

	mov	CX,[trapez_a+koizoid_x]
	mov	BP,[trapez_b+koizoid_x]

@@YLOOP:
	cmp	SI,1234h
	org $-2
koizoid_yb_adr dw ?
	ja	short @@SKIP_HLINE

	mov	AX,1234h
	org $-2
koizoid_clipxl_1 dw ?  ; ClipXL
	sub	CX,AX
	mov	BX,BP
	sub	BX,AX

	test	CX,BX
	js	short @@SKIP_HLINE

	cmp	CX,BX
	jg	short @@S10
	xchg	CX,BX
@@S10:
	cmp	BH,80h  ; if BX < 0 then BX := 0
	sbb	AX,AX
	and	BX,AX

	mov	DI,1234h  ; ClipXW
	org $-2
koizoid_clipxw_1 dw ?
	sub	CX,DI  ; if CX >= ClipXW then   CX := ClipXW
	sbb	AX,AX
	and	CX,AX
	add	CX,DI

	sub	CX,BX  ; CX := bitlen
  ; BX := left-x
	jl	short @@SKIP_HLINE

	add	BX,1234h  ; ClipXL
	org $-2
koizoid_clipxl_2 dw ?
	mov	DI,BX  ; addr := yaddr + xl div $10 * 2
	shr	DI,4
	shl	DI,1
	add	DI,SI

	and	BX,0Fh  ; BX := xl and $0F
	add	CX,BX
	sub	CX,16
	shl	BX,1
	mov	AX,[EDGES+BX]
	not	AX
if GAME ge 3
	and	AX,trapezoid_hmask
endif

	mov	BX,CX
	and	BX,0Fh
	shl	BX,1

	sar	CX,4
	js	short @@LASTW
	stosw
if GAME ge 3
	mov	AX,trapezoid_hmask
else
	mov	AX,0FFFFh
endif
	rep stosw
@@LASTW:	and	AX,[EDGES+2+BX]
	stosw

@@SKIP_HLINE:
	add	[trapez_a+koizoid_s],1234h
	org $-2
koizoid_trapez_a_dlx	dw ?
	mov	CX,[trapez_a+koizoid_x]
	adc	CX,1234h
	org $-2
koizoid_trapez_a_d	dw ?
	mov	[trapez_a+koizoid_x],CX

	add	[trapez_b+koizoid_s],1234h
	org $-2
koizoid_trapez_b_dlx	dw ?
	adc	BP,1234h
	org $-2
koizoid_trapez_b_d	dw ?

	add	SI,80  ; yadr
	dec	DX  ; ylen
	js	short @@OWARI
	jmp	@@YLOOP
@@OWARI:
	mov	[trapez_b+koizoid_x],BP
	pop	BP
	ret
	EVEN
draw_trapezoid	ENDP

end
