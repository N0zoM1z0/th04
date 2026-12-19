; Read the extended header of an open BFNT file, as master.lib's
; bfnt_extend_header_analysis(header, handle). Far Pascal; returns the
; palette flag.

include src/shared/runtime/master_large.inc
include src/shared/hardware/super.inc
    .data
    .code _TEXT
extrn SMEM_RELEASE:near
extrn SMEM_WGET:near

func BFNT_EXTEND_HEADER_ANALYSIS
	push	BP
	mov	BP,SP
	push	SI

	@@handle	= (RETSIZE+1+DATASIZE)*2
	@@header	= (RETSIZE+1)*2

	CLD
	_push	DS
	_lds	BX,[BP+@@header]
	mov	CX,[BX].extSize
	mov	SI,[BX].hdrSize
	_pop	DS

	mov	AX,0
	jcxz	short @@FALL

	push	CX
	_call	SMEM_WGET
	jc	short @@FALL

	push	DS
	mov	DS,AX  ;segment
	xor	DX,DX
	mov	BX,[BP+@@handle]
	mov	AH,3fh  ; read handle
	int	21h
	mov	AX,InvalidData
	jc	short @@return

	mov	DX,SI
	xor	SI,SI
	EVEN

@@next_header:
	lodsb
	cmp	AL,10h
	jz	short @@clear
	add	SI,DX
	sub	SI,3
	lodsw
	or	AX,AX
	jz	short @@noclear
	sub	CX,DX
	mov	DX,AX
	ja	short @@next_header
@@noclear:
	xor	AX,AX
	jmp	short @@return
	EVEN
@@clear:	lodsw
	lodsb
	and	AX,000fh
	EVEN
@@return:
	mov	BX,DS
	pop	DS
	push	BX
	_call	SMEM_RELEASE
@@FALL:
	pop	SI
	pop	BP
	ret	(1+DATASIZE)*2
endfunc

end
