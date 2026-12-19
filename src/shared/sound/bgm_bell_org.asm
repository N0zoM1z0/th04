; Silence the beeper and restore its mode, as master.lib's _bgm_bell_org().

include src/shared/runtime/master_large.inc
include src/shared/sound/bgm.inc
    .data
extrn Machine_State:word
    .code _TEXT

func _BGM_BELL_ORG
	test	Machine_State,10h
	jnz	short B_B_ORG_PCAT

  ; B_B_ORG_PC98:
	xor	AX,AX
	mov	ES,AX
	test	byte ptr ES:[0501H],80h
	mov	BX,TVAL8ORG/2
	jnz	short B_B_ORG_CLOCK8MHZ
	mov	BX,TVAL10ORG/2
B_B_ORG_CLOCK8MHZ:
	mov	DX,BEEP_CNT
	mov	AL,BL
	out	DX,AL  ; 98
	mov	AL,BH
	out	DX,AL  ; 98
	mov	AL,BEEP_OFF
	out	BEEP_SW,AL  ; 98
	ret
B_B_ORG_PCAT:
	in	AL,61h
	and	AL,not 3
	out	61h,AL  ; AT
	ret
endfunc

end
