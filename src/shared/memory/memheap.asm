; master.lib's heap: hmem_alloc(parasize), hmem_allocbyte(bytesize) and
; hmem_free(seg). All are far Pascal; allocation returns the segment with CF
; clear, or CF set.

include src/shared/runtime/master_large.inc
    .data
extrn mem_AllocID:word
extrn mem_EndMark:word
extrn mem_FirstHole:word
extrn mem_OutSeg:word
extrn mem_TopHeap:word
extrn mem_TopSeg:word
    .code _TEXT
extrn MEM_ASSIGN_ALL:near

MEMHEAD STRUC
using	dw	?
nextseg	dw	?
mem_id	dw	?
MEMHEAD	ENDS

func HMEM_ALLOCBYTE  ; hmem_allocbyte() {
	push	BX
	mov	BX,SP
	bytesize = (RETSIZE+1)*2
	mov	BX,SS:[BX+bytesize]
	add	BX,15
	rcr	BX,1
	shr	BX,1
	shr	BX,1
	shr	BX,1
	jmp	short hmem_allocb
endfunc  ; }

func HMEM_ALLOC  ; hmem_alloc() {
	push	BX
	mov	BX,SP
	parasize = (RETSIZE+1)*2

	mov	BX,SS:[BX+parasize]
hmem_allocb:
	cmp	mem_TopSeg,0  ; house keeping
	jne	short A_S
	_call	MEM_ASSIGN_ALL
A_S:
	push	CX
	push	ES

	test	BX,BX
	jz	short NO_MEMORY  ; house keeping
	mov	AX,mem_OutSeg
	sub	AX,mem_EndMark
	cmp	BX,AX
	jae	short NO_MEMORY  ; house keeping (add 95/3/19)

	inc	BX

	mov	AX,mem_FirstHole
	test	AX,AX
	jz	short ALLOC_CENTER

SEARCH_HOLE_S:
	mov	CX,mem_OutSeg
SEARCH_HOLE:
	mov	ES,AX
	mov	AX,ES:[MEMHEAD.nextseg]
	cmp	ES:[MEMHEAD.using],0
	jne	short SEARCH_HOLE_E
	mov	CX,ES
	add	CX,BX
	jc	short SEARCH_HOLE_E0  ; 95/3/22
	cmp	CX,AX  ; now+size <= next
	jbe	short FOUND_HOLE
SEARCH_HOLE_E0:
	mov	CX,mem_OutSeg
SEARCH_HOLE_E:
	cmp	AX,CX
	jne	short SEARCH_HOLE

ALLOC_CENTER:
	mov	AX,mem_TopHeap
	mov	CX,AX
	sub	AX,BX
	jc	short NO_MEMORY  ; 95/3/22
	cmp	AX,mem_EndMark
	jb	short NO_MEMORY
	mov	mem_TopHeap,AX
	mov	ES,AX
	mov	ES:[MEMHEAD.nextseg],CX
	mov	ES:[MEMHEAD.using],1
	mov	BX,AX
	jmp	short RETURN

NO_MEMORY:
	mov	AX,0
	mov	mem_AllocID,AX
	stc
	pop	ES
	pop	CX
	pop	BX
	ret	2

  ; ES=now
  ; AX=next
  ; CX=now+size
FOUND_HOLE:
	sub	AX,CX
	cmp	AX,1
	jbe	short JUST_FIT
	add	AX,CX
	mov	ES:[MEMHEAD.using],1
	mov	ES:[MEMHEAD.nextseg],CX
	mov	BX,ES
	mov	ES,CX
	mov	ES:[MEMHEAD.nextseg],AX
	mov	ES:[MEMHEAD.using],0
	cmp	BX,mem_FirstHole
	jne	short RETURN
	mov	mem_FirstHole,CX
	jmp	short RETURN

JUST_FIT:
	mov	ES:[MEMHEAD.using],1
	mov	BX,ES
	cmp	BX,mem_FirstHole
	jne	short RETURN
	mov	AX,mem_OutSeg
	mov	CX,BX
	push	BX
SEARCH_NEXT_HOLE:
	les	CX,ES:[0]  ; CX=using, ES=nextseg
	jcxz	short FOUND_NEXT_HOLE
	mov	BX,ES
	cmp	BX,AX
	jb	short SEARCH_NEXT_HOLE
	xor	BX,BX
FOUND_NEXT_HOLE:
	mov	mem_FirstHole,BX
	pop	BX
  ; jmp	short RETURN

RETURN:	mov	ES,BX
	mov	AX,0
	xchg	AX,mem_AllocID
	mov	ES:[MEMHEAD.mem_id],AX
	lea	AX,[BX+1]
	clc
NO_THANKYOU:
	pop	ES
	pop	CX
	pop	BX
	ret	2
endfunc  ; }


func HMEM_FREE  ; hmem_free() {
	push	BX
	mov	BX,SP
	push	CX
	push	ES
	memseg = (RETSIZE+1)*2
	mov	BX,SS:[BX+memseg]
	dec	BX
	mov	ES,BX
	cmp	BX,mem_TopHeap
	je	short EXPAND_CENTER
	jb	short NO_THANKYOU

	xor	BX,BX
	cmp	ES:[BX].MEMHEAD.using,1
	jne	short NO_THANKYOU
	mov	ES:[BX].MEMHEAD.using,BX  ; using <- 0
	mov	CX,mem_FirstHole
	mov	AX,ES
	mov	mem_FirstHole,AX
	jcxz	short FREE_RETURN
	cmp	AX,CX
	jb	short CONNECT_START
	mov	AX,CX
	mov	mem_FirstHole,AX
CONNECT_START:

	mov	CX,AX
	mov	AX,ES:[BX].MEMHEAD.nextseg

	cmp	AX,mem_OutSeg
	jne	short NO_TAIL
	mov	AX,ES
NO_TAIL:
	push	DS
CONNECT_FREE:
	mov	DS,CX  ; DS<-CX
	mov	CX,[BX].MEMHEAD.nextseg  ; CX=next seg
	cmp	CX,AX
	ja	short CONNECT_SKIP_OVER
	cmp	[BX].MEMHEAD.using,BX
	jne	short CONNECT_FREE
CONNECT_FREE2:
	mov	ES,CX  ; ES<-CX(=next seg)
	cmp	ES:[BX].MEMHEAD.using,BX
	jne	short CONNECT_FREE
	mov	CX,ES:[BX].MEMHEAD.nextseg
	mov	[BX].MEMHEAD.nextseg,CX
	cmp	CX,AX
	jbe	short CONNECT_FREE2
CONNECT_SKIP_OVER:
	pop	DS
	jmp	short FREE_RETURN

	EVEN
EXPAND_CENTER:
	xor	BX,BX
	mov	AX,ES:[BX].MEMHEAD.nextseg
	mov	mem_TopHeap,AX
	cmp	AX,mem_OutSeg
	je	short FREE_RETURN
	mov	ES,AX
	cmp	ES:[BX].MEMHEAD.using,BX
	jne	short FREE_RETURN

	mov	AX,ES:[BX].MEMHEAD.nextseg
	mov	mem_TopHeap,AX
	mov	CX,mem_OutSeg
	cmp	AX,CX
	je	short FREE_LOST_HOLE
	jmp	short X_SEARCH_HOLE
	EVEN
X_SEARCH_NEXT_HOLE:
	mov	AX,ES:[BX].MEMHEAD.nextseg
	cmp	AX,CX
	je	short FREE_LOST_HOLE
X_SEARCH_HOLE:
	mov	ES,AX
	cmp	ES:[BX].MEMHEAD.using,BX
	jne	short X_SEARCH_NEXT_HOLE
	mov	BX,ES
FREE_LOST_HOLE:
	mov	mem_FirstHole,BX

FREE_RETURN:
	clc
	pop	ES
	pop	CX
	pop	BX
	ret	2
endfunc  ; }

end
