; Start a sound effect, as master.lib's bgm_sound(num). Far Pascal.

include src/shared/runtime/master_large.inc
include src/shared/sound/bgm.inc
extrn _BGM_BELL_ORG:far
    .data
extrn esound:byte
extrn glb:byte
    .code _TEXT

func BGM_SOUND
	mov	BX,SP
	push	SI
	num	= (RETSIZE+0)*2
	mov	SI,SS:[BX+num]
	cmp	SI,1
	jl	short @@ILLEGAL
	cmp	SI,glb.snum
	jle	short @@OK
@@ILLEGAL:
	mov	AX,BGM_NO_MUSIC
	pop	SI
	ret	2
@@OK:
	cmp	glb.sound,ON
	jne	short @@NOSOUND
	call	_BGM_BELL_ORG
	mov	glb.scnt,SI
  ;esound[glb.scnt - 1].sptr = esound[glb.scnt - 1].sbuf;
	mov	BX,SI
	shl	BX,3
	mov	AX,offset esound-8
	add	BX,AX
	mov	AX,word ptr [BX].sbuf+2
	mov	word ptr [BX].sptr+2,AX
  ;	mov	AX,word ptr [BX].sbuf
  ;	mov	word ptr [BX].sptr,AX
	mov	word ptr [BX].sptr,0
	mov	glb.effect,ON
@@NOSOUND:
	xor	AX,AX  ;AX = BGM_COMPLETE
	pop	SI
	ret	2
endfunc

end
