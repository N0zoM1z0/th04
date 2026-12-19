; Release a temporary block from the top of the heap, as master.lib's
; smem_release(seg). Far Pascal.

include src/shared/runtime/master_large.inc
    .data
extrn mem_EndMark:word
    .code _TEXT

func SMEM_RELEASE
	push	BX
	mov	BX,SP
	memseg	= (RETSIZE+1)*2
	mov	BX,SS:[BX+memseg]
	mov	mem_EndMark,BX
	pop	BX
	ret	2
endfunc

end
