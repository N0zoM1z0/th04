; Skip the extended header of an open BFNT file, as master.lib's
; bfnt_extend_header_skip(header, handle). Far Pascal.

include src/shared/runtime/master_large.inc
include src/shared/hardware/super.inc
    .data
    .code _TEXT

func BFNT_EXTEND_HEADER_SKIP
	mov	BX,SP

	@@handle	   = (RETSIZE+DATASIZE)*2
	@@bfntheader = (RETSIZE+0)*2

	mov	CX,SS:[BX+@@handle]
	_les	BX,SS:[BX+@@bfntheader]
   l_	<mov	DX,ES:[BX].extSize>
   s_	<mov	DX,[BX].extSize>
  ;	mov	AX,4200h	; DOS: SEEK HANDLE (from TOP)
	mov	AX,4201h  ; DOS: SEEK HANDLE (from current)
	mov	BX,CX
	xor	CX,CX
  ;	add	DX,BFNT_HEADER_SIZE
  ;	adc	CX,CX
	int	21h
	mov	AX,InvalidData
	jc	short @@QUIT
	mov	AX,NoError
@@QUIT:
	ret	(DATASIZE+1)*2
endfunc

end
