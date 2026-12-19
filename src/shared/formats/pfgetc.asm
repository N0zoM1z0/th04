; Read one byte of a packed-file member, as master.lib's pfgetc(pf), with
; its per-compression readers (pfgetc1 decompresses, pfgetx0 and pfgetx1 read
; stored and encrypted data).

include src/shared/runtime/master_large.inc
include src/shared/formats/pf.inc
    .data
    .code _TEXT
extrn BGETC:near

func PFGETC  ; pfgetc() {
	push	BP
	mov	BP,SP

  ;arg	pf:word
	pf	= (RETSIZE+1)*2

	mov	ES,[BP+pf]
	call	word ptr ES:[pf_getc]

	pop	BP
	ret	(1)*2
endfunc  ; }


	public PFGETC1
PFGETC1 proc near  ; pfgetc1() {
	cmp	ES:[pf_cnt],0
	jz	short @@PFGETC1_getx
	dec	ES:[pf_cnt]
	add	word ptr ES:[pf_loc],1
	adc	word ptr ES:[pf_loc + 2],0
	mov	AX,ES:[pf_ch]
	ret

@@PFGETC1_getx:
	call	word ptr ES:[pf_getx]
	test	AH,AH
	jnz	short @@PFGETC1_return

	cmp	AX,ES:[pf_ch]
	mov	ES:[pf_ch],AX
	jne	short @@PFGETC1_return

	push	AX
	call	word ptr ES:[pf_getx]
	test	AH,AH
	jnz	short @@PFGETC1_return1
	mov	ES:[pf_cnt],AX
	sub	word ptr ES:[pf_loc],1
	sbb	word ptr ES:[pf_loc + 2],0
@@PFGETC1_return1:
	pop	AX

@@PFGETC1_return:
	ret
PFGETC1	endp  ; }


	public PFGETX0
PFGETX0 proc near  ; pfgetx0() {
	mov	AX,word ptr ES:[pf_read]
	mov	DX,word ptr ES:[pf_read + 2]
	cmp	DX,word ptr ES:[pf_size + 2]
	jb	short @@PFGETX0_getc
	ja	short @@PFGETX0_eof
	cmp	AX,word ptr ES:[pf_size]
	jb	short @@PFGETX0_getc
@@PFGETX0_eof:
	mov	AX,EOF
	ret

@@PFGETX0_getc:
	add	AX,1
	adc	DX,0
	mov	word ptr ES:[pf_read],AX
	mov	word ptr ES:[pf_read + 2],DX

	add	word ptr ES:[pf_loc],1
	adc	word ptr ES:[pf_loc + 2],0

	push	ES
	push	ES:[pf_bf]
	_call	BGETC
	pop	ES

	ret
PFGETX0	endp  ; }


	public PFGETX1
PFGETX1 proc near  ; pfgetx1() {
	call	PFGETX0
	or	AH,AH  ; == EOF?
	jnz	short @@PFGETX1_return

	xor	AL,ES:[pf_key]
  ; Not used in Touhou
  ;	ror	AL,4

@@PFGETX1_return:
	ret
PFGETX1	endp  ; }
	db	0  ; word alignment

end
