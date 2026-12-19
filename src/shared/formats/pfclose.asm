; Close a packed-file member, as master.lib's pfclose(pf). Far Pascal.

include src/shared/runtime/master_large.inc
include src/shared/formats/pf.inc
    .data
    .code _TEXT
extrn BCLOSER:near
extrn HMEM_FREE:near

func PFCLOSE  ; pfclose() {
	push	BP
	mov	BP,SP

  ;arg	pf:word
	pf	= (RETSIZE+1)*2

	mov	ES,[BP+pf]
	push	ES:[pf_bf]
	_call	BCLOSER

	push	word ptr [BP+pf]
	_call	HMEM_FREE

	pop	BP
	ret	(1)*2
endfunc  ; }

end
