; Advance the current sound effect by one step, as master.lib's
; _bgm_effect_sound(). Called from the timer hook.

include src/shared/runtime/master_large.inc
include src/shared/sound/bgm.inc
    .data
extrn esound:byte
extrn glb:byte
extrn Machine_State:word
    .code _TEXT

func _BGM_EFFECT_SOUND  ; _bgm_effect_sound() {
  ;if (*(esound[glb.scnt - 1].sptr) == SEND)
	mov	AX,glb.scnt
	dec	AX
	shl	AX,3  ; * (type SESOUND)
	mov	BX,AX
	les	BX,esound[BX].sptr
	mov	CX,ES:[BX]
	mov	BX,AX
	jcxz	short B_E_SND_END_OF_SOUND  ; cmp	CX,SEND / jne

  ;bgm_bell2(*(esound[glb.scnt - 1].sptr)++);
	add	word ptr esound[BX].sptr,2

	test	Machine_State,10h  ; PC/AT
	jz	short B_E_SND_PC98
  ; PCAT:
	in	AL,61h
	or	AL,3
	out	61h,AL  ; AT

	mov	DX,0012h
	mov	AX,34dch
	mov	BX,BEEP_CNT_AT
	jmp	short B_E_SND_CLOCK8MHZ
	EVEN
B_E_SND_PC98:
	mov	AL,BEEP_ON
	out	BEEP_SW,AL  ; 98

	mov	BX,BEEP_CNT

  ;spval = (CLOCK_CHK ? 1997000L : 2458000L) / hertz;
	xor	DX,DX
	mov	ES,DX
	test	byte ptr ES:[0501H],80h
	mov	DX,001eh
	mov	AX,7800h
	jnz	short B_E_SND_CLOCK8MHZ
	mov	DX,0025h
	mov	AX,8000h
B_E_SND_CLOCK8MHZ:
	cmp	CX,DX
	ja	short B_E_SND_NORMAL
	mov	AX,0ffffh
	jmp	short B_E_SND_PLAY
	EVEN
B_E_SND_NORMAL:
	div	CX
B_E_SND_PLAY:
	mov	DX,BX  ; BEEP_CNT
	out	DX,AL  ; 98,AT
	mov	AL,AH
	out	DX,AL  ; 98,AT

  ;	mov	AL,BEEP_ON
  ;	out	BEEP_SW,AL

	xor	AX,AX  ; NOTFIN
	ret
	EVEN

B_E_SND_END_OF_SOUND:
  ;esound[glb.scnt - 1].sptr = (uint far *)esound[glb.scnt - 1].sbuf;
	mov	AX,word ptr esound[BX].sbuf+2
	mov	word ptr esound[BX].sptr+2,AX
  ;	mov	AX,word ptr esound[BX].sbuf
  ;	mov	word ptr esound[BX].sptr,AX
	mov	word ptr esound[BX].sptr,0
	mov	AX,FINISH
	ret
endfunc  ; }

end
