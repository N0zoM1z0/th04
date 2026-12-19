; Allocate a heap block of a 32-bit byte count, as master.lib's
; hmem_lallocate(bytesize). Far Pascal; returns the segment, CF set on
; failure.

include src/shared/runtime/master_large.inc
    .data
    .code _TEXT
extrn HMEM_ALLOC:near

func HMEM_LALLOCATE  ; hmem_lallocate() {
	push	BX
	mov	BX,SP
	byteh = (RETSIZE+2)*2
	bytel = (RETSIZE+1)*2
	mov	AX,SS:[BX+byteh]
	mov	BX,SS:[BX+bytel]
	add	BX,15
	adc	AX,0

	shr	AX,1
	rcr	BX,1
	shr	AX,1
	rcr	BX,1
	shr	AX,1
	rcr	BX,1
	shr	AX,1
	jnz	short @@NOMEM
	rcr	BX,1

	push	BX
	_call	HMEM_ALLOC
	pop	BX
	ret	4

@@NOMEM:
	mov	AX,0
	stc
	pop	BX
	ret	4
endfunc  ; }

end
