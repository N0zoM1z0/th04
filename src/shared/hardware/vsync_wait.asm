; Wait for the next VSync, as master.lib's vsync_wait(). Far; counts with
; the VSync interrupt once vsync_start() runs, else polls the GDC.

include src/shared/runtime/master_large.inc
    .data
extrn vsync_Count1:word
extrn vsync_OldMask:byte
    .code _TEXT

func VSYNC_WAIT  ; vsync_wait() {
	cmp	vsync_OldMask,0
	jnz	short @@USING_INT

@@RUNNING:
	jmp	short $+2
	jmp	short $+2
	in	AL,0a0h
	test	AL,20h
	jnz	short @@RUNNING
@@SLEEPING:
	jmp	short $+2
	jmp	short $+2
	in	AL,0a0h
	test	AL,20h
	jz	short @@SLEEPING
	ret

@@USING_INT:
	mov	AX,vsync_Count1
@@INT_WAIT:
	cmp	AX,vsync_Count1
	je	short @@INT_WAIT
	ret
endfunc  ; }

end
