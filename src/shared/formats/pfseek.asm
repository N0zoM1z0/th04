; Skip forward in a packed-file member, as master.lib's pfseek(pf, offset).
; Far Pascal; returns the new position.

include src/shared/runtime/master_large.inc
include src/shared/formats/pf.inc
    .data
    .code _TEXT

func PFSEEK  ; pfseek() {
	push	BP
	mov	BP,SP
	push	DI

  ;arg	pf:word,loc:dword
	@@pf	= (RETSIZE+3)*2
	@@loc	= (RETSIZE+1)*2

	mov	ES,[BP+@@pf]

	inc	word ptr [BP+@@loc + 2]
	mov	DI,word ptr [BP+@@loc]
	or	DI,DI
	jz	short @@_next
@@_loop:
	call	ES:[pf_getc]
	test	AH,AH
	jnz	short @@_over

	dec	DI
	jnz	short @@_loop
@@_next:	dec	word ptr [BP+@@loc + 2]
	jnz	short @@_loop
@@_over:
	mov	AX,word ptr ES:[pf_loc]
	mov	DX,word ptr ES:[pf_loc+2]

	pop	DI
	pop	BP
	ret	(3)*2
endfunc  ; }

end
