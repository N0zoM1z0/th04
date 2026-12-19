; Detect the machine type into Machine_State, as master.lib's get_machine().
; Far; returns the type.

include src/shared/runtime/master_large.inc
    .data
    .code _TEXT
extrn CHECK_MACHINE_FMR:near
extrn GET_MACHINE_98:near
extrn GET_MACHINE_AT:near

FMR_MACHINE	EQU	01000000b

func GET_MACHINE  ; get_machine(void)
	_call	CHECK_MACHINE_FMR
	jz	short @@FMR_RET
	mov	ah,0fh
	int	10h  ; get text mode (DOS/V)
	cmp	ah,0fh
	jnz	@@ZUN1
	nop
	nop
	jmp	GET_MACHINE_98
@@ZUN1:
	jmp	GET_MACHINE_AT
@@FMR_RET:
	mov	AX,FMR_MACHINE
	ret
endfunc

end
