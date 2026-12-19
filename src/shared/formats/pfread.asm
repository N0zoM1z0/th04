; Read bytes from a packed-file member, as master.lib's pfread(buf, size,
; pf). Far Pascal; returns the bytes read.

include src/shared/runtime/master_large.inc
include src/shared/formats/pf.inc
    .data
    .code _TEXT

func PFREAD  ; pfread() {
	push	BP
	mov	BP,SP
	push	SI
	push	DI

  ;arg	buf:dword,siz:word,pf:word
	@@buf	= (RETSIZE+3)*2
	@@siz	= (RETSIZE+2)*2
	@@pf	= (RETSIZE+1)*2

	CLD
	mov	SI,[BP+@@siz]
	mov	DI,[BP+@@buf]
	test	SI,SI
	jz	short @@_return

@@_loop:
	mov	ES,[BP+@@pf]
	call	ES:[pf_getc]

	inc	AH
	jz	short @@_return
	mov	ES,[BP+@@buf + 2]
	stosb
	dec	SI
	jnz	short @@_loop

@@_return:
	mov	AX,DI
	sub	AX,[BP+@@buf]

	pop	DI
	pop	SI
	pop	BP
	ret	(4)*2
endfunc  ; }

end
