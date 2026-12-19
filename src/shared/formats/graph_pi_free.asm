; Free a loaded PI image and its comment, as master.lib's
; graph_pi_free(PiHeader far *header, void far *image). Far Pascal.

include src/shared/runtime/master_large.inc
include src/shared/formats/pi.inc
extrn HMEM_FREE:far
    .data
    .code _TEXT

func GRAPH_PI_FREE  ; graph_pi_free() {
	push	BP
	mov	BP,SP
	@@header = (RETSIZE+3)*2
	@@image_segment = (RETSIZE+2)*2
	@@image_offset = (RETSIZE+1)*2

	xor	CX,CX

    s_ <push	DS>
    s_ <pop	ES>
	_les	BX,[BP+@@header]
	mov	AX,(PiHeader ptr ES:[BX]).comment_segment
	test	AX,AX
	jz	short NO_COMMENT
	push	AX
	call	HMEM_FREE
	mov	(PiHeader ptr ES:[BX]).commentlen,CX
	mov	(PiHeader ptr ES:[BX]).comment_segment,CX
	mov	(PiHeader ptr ES:[BX]).comment_offset,CX

NO_COMMENT:
	mov	AX,(PiHeader ptr ES:[BX]).maex_segment
	test	AX,AX
	jz	short NO_MACHINEINFO
	push	AX
	call	HMEM_FREE
	mov	(PiHeader ptr ES:[BX]).maexlen,CX
	mov	(PiHeader ptr ES:[BX]).maex_segment,CX
	mov	(PiHeader ptr ES:[BX]).maex_offset,CX

NO_MACHINEINFO:
	mov	AX,[BP+@@image_segment]
	test	AX,AX
	jz	short NO_IMAGE
	push	AX
	call	HMEM_FREE

NO_IMAGE:

	pop	BP
	ret	(DATASIZE+2)*2
endfunc  ; }

end
