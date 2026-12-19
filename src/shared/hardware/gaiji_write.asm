; Write gaiji patterns to CG RAM, as master.lib's gaiji_write(chr, pattern)
; and gaiji_write_all(patterns). Far Pascal.

include src/shared/runtime/master_large.inc
    .data
    .code _TEXT

SETFONTW proc near
	out	0a1h,AL
	mov	AL,AH
	out	0a3h,AL

	mov	CX,16
	mov	BX,0
@@GLOOP:	mov	AL,BL
	or	AL,20h
	out	0a5h,AL
	lodsw
	out	0a9h,AL
	mov	AL,BL
	out	0a5h,AL
	mov	AL,AH
	out	0a9h,AL
	inc	BX
	loop	short @@GLOOP
	ret
SETFONTW endp


func GAIJI_WRITE
	push	DS
	push	SI
	mov	DX,SP
	CLI
	add	SP,(RETSIZE+2)*2
	pop	SI  ; pattern
	pop	DS  ; FP_SEG(pattern)
	pop	AX  ; chr
	mov	SP,DX
	STI

	mov	AH,0
	add	AX,5680h
	and	AL,7fh

	push	AX
	mov	AL,0bh
	out	68h,AL
	pop	AX
	call	SETFONTW
	mov	AL,0ah
	out	68h,AL

	pop	SI
	pop	DS
	ret	6
endfunc

func GAIJI_WRITE_ALL
	push	DS
	push	SI

	@@patterns = (RETSIZE+2)*2

	mov	SI,SP
	lds	SI,SS:[SI+@@patterns]

	mov	AL,0bh
	out	68h,AL

	mov	DX,0
@@WLOOP:
	mov	AX,DX
	adc	AX,5680h
	and	AL,7fh
	call	SETFONTW
	inc	DL
	jnz	short @@WLOOP

	mov	AL,0ah
	out	68h,AL

	pop	SI
	pop	DS
	ret	4
endfunc

end
