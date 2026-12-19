; Give master.lib's heap a memory range, as mem_assign(top_seg, parasize)
; and mem_assign_all(). Both are far.

include src/shared/runtime/master_large.inc
    .data
extrn mem_EndMark:word
extrn mem_FirstHole:word
extrn mem_MyOwn:word
extrn mem_OutSeg:word
extrn mem_Reserve:word
extrn mem_TopHeap:word
extrn mem_TopSeg:word
    .code _TEXT

func MEM_ASSIGN
	push	BP
	mov	BP,SP
	top_seg  = (RETSIZE+2)*2
	parasize = (RETSIZE+1)*2

	mov	AX,[BP+top_seg]
	mov	mem_TopSeg,AX
	mov	mem_EndMark,AX
	add	AX,[BP+parasize]
	mov	mem_OutSeg,AX
	mov	mem_TopHeap,AX
	mov	mem_FirstHole,0
	mov	mem_MyOwn,0
	clc

	pop	BP
	ret	4
endfunc

  ; void mem_assign_all( void ) ;
func MEM_ASSIGN_ALL
	push	BX
	mov	BX,-1
	mov	AH,48h
	int	21h
	mov     AX,mem_Reserve
	cmp     BX,AX
	jbe     short ALL_ALLOC
	sub     BX,AX
ALL_ALLOC:
	mov	AH,48h
	int	21h
	jc	short NOMEM
	push	AX
	push	AX
	push	BX
	call	MEM_ASSIGN
	mov	mem_MyOwn,1
	pop	AX
NOMEM:
	pop	BX
	ret
endfunc

end
