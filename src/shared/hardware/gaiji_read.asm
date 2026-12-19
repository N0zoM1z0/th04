; Read gaiji patterns from CG RAM, as master.lib's gaiji_read(chr, pattern)
; and gaiji_read_all(patterns). Far Pascal; both read the left half of each
; row first.

include src/shared/runtime/master_large.inc
    .data
    .code _TEXT

GETFONTW proc near
	out	0a1h,AL
	mov	AL,AH
	out	0a3h,AL

	mov	CX,16
	mov	BX,0
@@GLOOP:	mov	AL,BL
	out	0a5h,AL
	in	AL,0a9h
	mov	AH,AL
	mov	AL,BL
	or	AL,20h
	out	0a5h,AL
	in	AL,0a9h
	stosw
	inc	BX
	loop	short @@GLOOP
	ret
GETFONTW endp

func GAIJI_READ
	push	DI
	mov	DX,SP
	CLI
	add	SP,(RETSIZE+1)*2
	pop	DI  ; pattern
	pop	ES  ; FP_SEG(readto)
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
	call	GETFONTW
	mov	AL,0ah
	out	68h,AL

	pop	DI
	ret	6
endfunc

func GAIJI_READ_ALL
	push	DI

	@@patterns = (RETSIZE+1)*2
	mov	DI,SP
	les	DI,SS:[DI+@@patterns]

	mov	AL,0bh
	out	68h,AL

	mov	DX,0
@@RLOOP:
	mov	AX,DX
	adc	AX,5680h
	and	AL,7fh
	call	GETFONTW
	inc	DL
	jnz	short @@RLOOP

	mov	AL,0ah
	out	68h,AL

	pop	DI
	ret	4
endfunc

end
