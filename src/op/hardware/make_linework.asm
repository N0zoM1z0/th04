; Set up an edge walker for a line from (x1, y1) to (x2, y2), as master.lib's
; make_linework. Near helper of the polygon fill.

include src/shared/runtime/master_large.inc
    .data
    .code _TEXT

PAGE 98,120
  ; gc_poly library - calc - trapezoid
  ; Subroutines:
  ;	make_linework
  ; Variables:
  ; Description:
  ; Binding Target:
  ;	asm routine
  ; Running Target:
  ;	NEC PC-9801 Normal mode
  ; Requiring Resources:
  ;	CPU: V30
  ; Assembler:
  ;	TASM 3.0
  ;	OPTASM 1.6
  ; Notes:
  ; Author:
  ; Revision History:
  ;	92/3/21 Initial(koizoid.asm)

make_lin_x	= 0
make_lin_dlx	= 2
make_lin_s	= 4
make_lin_d	= 6

  ;-------------------------------------------------------------------------
  ; IN:
  ; BREAKS:
  ;	AX,CX,DX,Flags
	public make_linework
	EVEN
make_linework	PROC NEAR
	push	SI
	mov	[BX+make_lin_x],DX  ; w.x = x1

	sub	AX,DX  ; AX = (x2 - x1)
	cmp	CX,1
	adc	CX,0
	cwd
	idiv	CX
	cmp	DX,8000h
	adc	AX,-1
	mov	[BX+make_lin_d],AX  ; w.d = (x2-x1)/(y2-y1)
	cmp	DX,8000h
	cmc
	sbb	SI,SI
	add	DX,SI
	xor	DX,SI
	xor	AX,AX
	div	CX
	add	AX,SI
	xor	AX,SI
	mov	[BX+make_lin_dlx],AX  ; w.dlx = (x2-x1)%(y2-y1)*0x10000L
	mov	word ptr [BX+make_lin_s],8000h  ; w.s = 8000h
	pop	SI
	ret
	EVEN
make_linework	ENDP

end
