; Rewind a packed-file member, as master.lib's pfrewind(pf). Far Pascal.

include src/shared/runtime/master_large.inc
include src/shared/formats/pf.inc
    .data
    .code _TEXT
extrn BSEEK_:near

func PFREWIND  ; pfrewind() {
	push	BP
	mov	BP,SP

  ;arg	pf:word
	@@pf	= (RETSIZE+1)*2

	mov	ES,[BP+@@pf]

	xor	AX,AX  ; AX = 0
	mov	ES:[pf_cnt],AX
	mov	ES:[pf_ch],EOF
	mov	word ptr ES:[pf_read],AX
	mov	word ptr ES:[pf_read + 2],AX
	mov	word ptr ES:[pf_loc],AX
	mov	word ptr ES:[pf_loc + 2],AX

  ;call	BSEEK_ Pascal,ES:[pf_bf],ES:[pf_home],AX
	push	ES:[pf_bf]
	push	word ptr ES:[pf_home+2]
	push	word ptr ES:[pf_home]
	push	AX
	_call	BSEEK_

	pop	BP
	ret	(1)*2
endfunc  ; }

end
