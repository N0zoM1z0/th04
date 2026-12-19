; Timer interrupt of master.lib's beeper driver (_bgm_timerhook): plays the
; music and the sound effect, and chains the original timer at its rate.

include src/shared/runtime/master_large.inc
include src/shared/sound/bgm.inc
extrn _BGM_BELL_ORG:far
extrn _BGM_EFFECT_SOUND:far
extrn _BGM_PLAY:far
    .data
extrn glb:byte
extrn intdiv:word
extrn Machine_State:word
    .code _TEXT

	public _BGM_TIMERHOOK
even
_BGM_TIMERHOOK proc far
	push	AX
	push	DS
	mov	AX,seg DGROUP
	mov	DS,AX

	test	Machine_State,010h  ; PC/AT?
	jz	short @@SET_98

	mov	AX,intdiv
	add	AX,4
	cmp	AX,glb.tval
	mov	intdiv,AX
	jbe	short @@END_AT
	mov	AX,glb.tval
	inc	AX
	sub	intdiv,AX
	jmp	short @@GO
	EVEN
@@SET_98:
	CLD

	mov	AX,glb.tval
	out	TIMER_CNT,AL  ; 98
	mov	AL,AH
	out	TIMER_CNT,AL  ; 98

@@GO:
	push	DX
	push	BX
	push	CX
	push	ES

	inc	glb.tcnt

	cmp	glb.tcnt,TCNTMAX
	jne	short @@CHECK_MANAGE_SOUND
	xor	AX,AX
	mov	glb.tcnt,AX
	cmp	glb.rflg,ON
	jne	short @@END_MANAGE_BGM
	push	AX
	push	PMAX
	push	AX
	call	_BGM_PLAY
	dec	AX  ;cmp	AX,FINISH
	jne	short @@END_MANAGE_BGM
	cmp	glb.repsw,OFF
	jne	short @@END_MANAGE_BGM
	mov	glb.rflg,OFF
	call	_BGM_BELL_ORG
	jmp	short @@END_MANAGE_BGM
	EVEN

@@END_AT:
	pop	DS
	pop	AX
	retn

even
@@CHECK_MANAGE_SOUND:
	test	glb.tcnt,3
	jne	short @@END_MANAGE_BGM
	cmp	glb.effect,ON
	jne	short @@END_MANAGE_BGM
	call	_BGM_EFFECT_SOUND
	dec	AX  ;cmp	AX,FINISH
	jne	short @@END_MANAGE_BGM
	mov	glb.effect,OFF
	cmp	glb.rflg,OFF
	jne	short @@END_MANAGE_BGM
	call	_BGM_BELL_ORG
even
@@END_MANAGE_BGM:
	pop	ES
	pop	CX
	pop	BX
	pop	DX

	test	Machine_State,010h  ; PC/AT?
	jnz	short @@END_AT
	mov	AL,EOI
	out	INTCTRL,AL  ; 98
	pop	DS
	pop	AX
	iret  ;***
	EVEN
_BGM_TIMERHOOK endp

end
