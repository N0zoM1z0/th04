; Allocate a temporary block from the top of the heap, as master.lib's
; smem_wget(bytesize). Far Pascal; returns the segment with CF clear, or CF
; set.

include src/shared/runtime/master_large.inc
    .data
extrn mem_EndMark:word
extrn mem_TopHeap:word
extrn mem_TopSeg:word
    .code _TEXT
extrn MEM_ASSIGN_ALL:near

retfunc ASSIGNALL
	_call	MEM_ASSIGN_ALL
	jc	short W_ERROR2
endfunc
  ; unsigned smem_wget( unsigned bytesize ) ;
func SMEM_WGET
	cmp	mem_TopSeg,0  ; house keeping
	je	short ASSIGNALL

	push	BX
	mov	BX,SP

	byte_size = (RETSIZE+1)*2

	mov	BX,SS:[BX+byte_size]
	add	BX,15
	rcr	BX,1  ;paragraph size
	shr	BX,1
	shr	BX,1
	shr	BX,1

	mov	AX,mem_EndMark
	add	BX,AX
	jc	short W_ERROR  ; more safety...

	cmp	mem_TopHeap,BX
	jc	short W_ERROR

	mov	mem_EndMark,BX
	pop	BX
	ret	2
	EVEN

W_ERROR:
	pop	BX
W_ERROR2:
	mov	AX,InsufficientMemory
	ret	2
endfunc

end
