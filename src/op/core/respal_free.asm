; Release the resident palette block, as master.lib's respal_free(). Far.

include src/shared/runtime/master_large.inc
    .data
extrn ResPalSeg:word
    .code _TEXT
extrn RESPAL_EXIST:near

func RESPAL_FREE
	mov	AX,ResPalSeg
	or	AX,AX
	jnz	short @@FREE
if GAME ge 2
	nop
endif
	_call	RESPAL_EXIST
	or	AX,AX
	jnz	short @@IGNORE
@@FREE:
	mov	ES,AX
	mov	AH,49h
	int	21h

	mov	ResPalSeg,0
@@IGNORE:
	ret
endfunc

end
