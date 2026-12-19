; Close a DOS file handle, as master.lib's large-model dos_close(handle).
; Far Pascal; FONTFILE_CLOSE is the same routine.

include src/shared/runtime/master_large.inc
    .data
    .code _TEXT

func DOS_CLOSE
endfunc
func FONTFILE_CLOSE  ; {
	mov	BX,SP
	@@handle	= (RETSIZE+0)*2

	mov	AH,3eh
	mov	BX,SS:[BX+@@handle]
	int	21h  ;close handle
	mov	AX,NoError
	jnc	short CLOSE_SUCCESS
	mov	AX,InvalidData
CLOSE_SUCCESS:
	ret	2
endfunc  ; }

end
