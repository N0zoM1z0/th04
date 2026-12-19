; Give the heap back, to DOS when it came from there, as master.lib's
; mem_unassign(). Far; returns 1 or 0.

include src/shared/runtime/master_large.inc
    .data
extrn mem_EndMark:word
extrn mem_MyOwn:word
extrn mem_OutSeg:word
extrn mem_TopHeap:word
extrn mem_TopSeg:word
    .code _TEXT

func MEM_UNASSIGN  ; mem_unassign() {
	cmp	mem_TopSeg,0
	je	short @@SUCCESS

if GAME eq 1
	mov	AX,mem_OutSeg  ; some heap type memory allocated
	cmp	mem_TopHeap,AX
	jne	short @@FAILURE
endif
	mov	AX,mem_TopSeg
if GAME eq 1
	cmp	mem_EndMark,AX  ; some stack type memory allocated
	jne	short @@FAILURE
endif
	mov	ES,AX  ; for free

	xor	AX,AX
	cmp	mem_MyOwn,AX
	mov	mem_TopSeg,AX
	je	short @@SUCCESS

	mov	AH,49h  ; free block
	int	21h

@@SUCCESS:
	mov	AX,1
	ret
@@FAILURE:
	xor	AX,AX
	stc
	ret
endfunc  ; }

end
