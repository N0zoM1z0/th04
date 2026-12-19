; Parse the next note of a part's score, as master.lib's _bgm_mget(part).

include src/shared/runtime/master_large.inc
include src/shared/sound/bgm.inc
extrn BGM_SET_TEMPO:far
    .data
extrn lcount:word
    .code _TEXT

GETNUMBER:
	les	BX,[SI].pptr
	mov	AL,ES:[BX]
	sub	AL,'0'
	cmp	AL,9
	ja	short @@GETNUMBERLOOPOUT
	sub	AH,AH
even
@@GETNUMBERLOOP:
  ;temp = temp * 10 + (*part2->ptr - '0');
	mov	DX,CX
	shl	DX,3
	add	DX,CX
	add	CX,DX
	add	CX,AX
	inc	BX
	mov	AL,ES:[BX]
	sub	AL,'0'
	cmp	AL,9
	jbe	short @@GETNUMBERLOOP
even
@@GETNUMBERLOOPOUT:
	mov	word ptr [SI].pptr,BX
	ret

func _BGM_MGET
	mov	BX,SP
	push	SI
	part2	= (RETSIZE+0)*2

	mov	SI,SS:[BX+part2]

	jmp	@@WHILEEND
even
@@WHILESTART:
	xor	CX,CX  ;temp = 0;
  ;switch (part2->note = *part2->ptr++) {
	mov	AL,ES:[BX]
	mov	byte ptr [SI].note,AL
	inc	word ptr [SI].pptr
	cbw
	cmp	AX,'O'
	jne	short @@SWITCH1
	jmp	@@OCTAVE
even
@@SWITCH1:
	sub	AX,'<'
	test	AL,1
	jne	short @@ONPU
	cmp	AX,'T' - '<'
	ja	short @@ONPU
	xchg	AX,BX
	jmp	word ptr CS:@@SWITCHTABLE[BX]
even
@@SWITCHTABLE:
	DW	@@DECOCTAVE
	DW	@@INCOCTAVE
	DW	@@ONPU
	DW	@@ONPU
	DW	@@ONPU
	DW	@@ONPU
	DW	@@ONPU
	DW	@@ONPU
	DW	@@SETLENGTH
	DW	@@TENOOT
	DW	@@ONPU
	DW	@@KYUUFU
	DW	@@SETTEMPO

even
@@KYUUFU:
	mov	byte ptr [SI].note,REST
	jmp	short @@NOTELENGTH

even
@@ONPU:
	mov	AL,byte ptr [SI].note
	sub	AL,'A'
	cmp	AL,'G' - 'A'
	ja	short @@WHILEEND
even
@@ONPUCHECK:
	les	BX,[SI].pptr
	mov	AL,ES:[BX]
	cmp	AL,'+'
	je	short @@SHARP
	cmp	AL,'#'
	jne	short @@NOTSHARP
@@SHARP:
	add	byte ptr [SI].note,DIVNUM
	inc	word ptr [SI].pptr
@@NOTSHARP:
	les	BX,[SI].pptr
	cmp	byte ptr ES:[BX],'-'
	jne	short @@NOTELENGTH
	add	byte ptr [SI].note,DIVNUM*2
	inc	word ptr [SI].pptr

even
@@NOTELENGTH:
	call	GETNUMBER
	mov	[SI].len,CX
	or	CX,CX
	jle	short NOTECHECK1
	cmp	CX,MINNOTE
	jle	short NOTECHECK2
NOTECHECK1:
	mov	CX,[SI].dflen
	mov	[SI].len,CX
NOTECHECK2:
  ;part2->lcnt = lcnt[part2->len * 2 - 1];
	mov	BX,CX
	shl	BX,2
	mov	AX,lcount[BX-2]
	mov	[SI].lcnt,AX
	les	BX,[SI].pptr
	cmp	byte ptr ES:[BX],'.'
	jne	short @@EXITTRUE
	mov	BX,AX
	sal	AX,1
	adc	AX,BX
	sar	AX,1
	mov	[SI].lcnt,AX
	inc	word ptr [SI].pptr
@@EXITTRUE:
	mov	AX,TRUE
	pop	SI
	ret	2

@@WHILEEND:
	les	BX,[SI].pptr
	cmp	byte ptr ES:[BX],0
	je	short @@EXITFALSE
	jmp	@@WHILESTART

@@EXITFALSE:
	xor	AX,AX
	pop	SI
	ret	2

even
@@SETLENGTH:
	call	GETNUMBER
	cmp	CX,MINNOTE
	ja	short @@WHILEEND
	mov	[SI].dflen,CX
	jmp	short @@WHILEEND

even
@@SETTEMPO:
	call	GETNUMBER
	push	CX
	call	BGM_SET_TEMPO
	jmp	short @@WHILEEND

even
@@OCTAVE:
	les	BX,[SI].SPART.pptr
	mov	AL,ES:[BX]
	sub	AL,'1'
	cmp	AL,7
	ja	short @@WHILEEND
	sub	AH,AH
	inc	AX
	mov	[SI].SPART.oct,AX
	inc	word ptr [SI].SPART.pptr
	jmp	short @@WHILEEND

even
@@DECOCTAVE:
	dec	[SI].SPART.oct
	cmp	[SI].SPART.oct,0
	jne	short @@WHILEEND
	inc	[SI].SPART.oct
	jmp	short @@WHILEEND

even
@@INCOCTAVE:
	inc	[SI].SPART.oct
	cmp	[SI].SPART.oct,9
	jne	short @@WHILEEND
	dec	[SI].SPART.oct
	jmp	short @@WHILEEND

even
@@TENOOT:
	les	BX,[SI].SPART.pptr
	mov	[SI].SPART.tnt,OFF
	cmp	byte ptr ES:[BX],'1'
	jne	short @@WHILEEND
	mov	[SI].SPART.tnt,ON
	jmp	short @@WHILEEND
endfunc

end
