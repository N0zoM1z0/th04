; Close a buffered file and free its buffer, as master.lib's bcloser(bf).
; Far Pascal.

include src/shared/runtime/master_large.inc
include src/shared/formats/pf.inc
    .data
    .code _TEXT
extrn HMEM_FREE:near

func BCLOSER  ; bcloser() {
	push	BP
	mov	BP,SP

  ;arg	bf:word
	bf	= (RETSIZE+1)*2

	mov	ES,[BP+bf]
	mov	BX,ES:[b_hdl]
	msdos	CloseHandle

	push	ES
	_call	HMEM_FREE

	pop	BP
	ret	(1)*2
endfunc  ; }

end
