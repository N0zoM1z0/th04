; Allocate the heap from DOS, as master.lib's mem_assign_dos(parasize). Far
; Pascal; returns 0 on success.

include src/shared/runtime/master_large.inc
    .data
extrn mem_MyOwn:word
    .code _TEXT
extrn MEM_ASSIGN:near

func MEM_ASSIGN_DOS
	push	BX
	mov	BX,SP
	parasize = (RETSIZE+1)*2

	mov	BX,SS:[BX+parasize]
	mov	AH,48h
	int	21h
	jc	short @@NOMEM
	push	AX
	push	BX
	_call	MEM_ASSIGN
	xor	AX,AX
	mov	mem_MyOwn,1
@@NOMEM:
	neg	AX
	pop	BX
	ret	2
endfunc

end
