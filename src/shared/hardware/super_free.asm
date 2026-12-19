; Free all sprite patterns and the work buffer, as master.lib's
; super_free(). Far.

include src/shared/runtime/master_large.inc
include src/shared/hardware/super.inc
    .data
extrn super_buffer:word
extrn super_charfree:word
extrn super_patnum:word
    .code _TEXT
extrn HMEM_FREE:near
extrn SUPER_CANCEL_PAT:near

func SUPER_FREE  ; super_free() {
	cmp	super_buffer,0
	je	short @@SKIP
	push	super_buffer
	_call	HMEM_FREE
	mov	super_buffer,0

	jmp	short FREESTART
PATFREE:
	dec	AX
	push	AX
	_call	SUPER_CANCEL_PAT

FREESTART:
	mov	AX,super_patnum
	test	AX,AX
	jnz	short PATFREE

	cmp	super_charfree,0
	je	short @@SKIP
	call	word ptr super_charfree
@@SKIP:
	ret
endfunc  ; }

end
