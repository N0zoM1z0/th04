; Set the music tempo, as master.lib's bgm_set_tempo(tempo). Far Pascal.

include src/shared/runtime/master_large.inc
include src/shared/sound/bgm.inc
    .data
extrn glb:byte
    .code _TEXT

func BGM_SET_TEMPO
	mov	BX,SP
	tempo	= (RETSIZE+0)*2
	mov	CX,SS:[BX+tempo]
	cmp	CX,TEMPOMIN
	jl	short @@ILLEGAL
	cmp	CX,TEMPOMAX
	jg	short @@ILLEGAL

	CLI

	mov	glb.tp,CX
	mov	AX,word ptr glb.clockbase
	mov	DX,word ptr glb.clockbase+2
	div	CX
	mov	glb.tval,AX

	STI

	xor	AX,AX  ; BGM_COMPLETE
	ret	2
@@ILLEGAL:
	mov	AX,BGM_EXTENT_ERR
	ret	2
endfunc

end
