; Detect an FM-R, as master.lib's check_machine_fmr. Near helper of
; get_machine(); sets ZF on an FM-R.

include src/shared/runtime/master_large.inc
    .data
    .code _TEXT

func CHECK_MACHINE_FMR
	mov	AX,0ffffh
	mov	ES,AX
	mov	AX,0fc00h
	sub	AX,ES:[0003h]
	ret
endfunc

end
