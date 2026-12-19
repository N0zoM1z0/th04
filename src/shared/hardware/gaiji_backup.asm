; Save and restore the gaiji (user-defined characters) to a heap block, as
; master.lib's gaiji_backup() and gaiji_restore(). Far; return 1 or 0.

include src/shared/runtime/master_large.inc
include src/shared/hardware/super.inc
extrn HMEM_ALLOC:far
extrn HMEM_FREE:far
    .data
backup_mseg	dw	0	; main memory segment of the backup
    .code _TEXT
extrn GAIJI_READ_ALL:near
extrn GAIJI_WRITE_ALL:near

GAIJISIZE equ 256*2*16

func GAIJI_BACKUP  ; {
	xor	AX,AX
	cmp	backup_mseg,AX
	jne	short @@B_END

	mov	AX,GAIJISIZE/16
	push	AX
	call	HMEM_ALLOC
	or	AX,AX
	jz	short @@B_END

	mov	backup_mseg,AX
	push	AX
	xor	AX,AX
	push	AX
	_call	GAIJI_READ_ALL
	mov	AX,1
@@B_END:
	ret
endfunc  ; }

func GAIJI_RESTORE  ; {
	mov	AX,backup_mseg
	test	AX,AX
	jz	short @@R_FAULT

	push	AX
	push	AX
	xor	AX,AX
	mov	backup_mseg,AX
	push	AX
	_call	GAIJI_WRITE_ALL
	call	HMEM_FREE
	mov	AX,1
@@R_FAULT:
	ret
endfunc  ; }

end
