; Install and remove the beeper driver's timer interrupt, as master.lib's
; _bgm_timer_init() and _bgm_timer_finish(). PC/AT machines use the RTC slot.

include src/shared/runtime/master_large.inc
include src/shared/sound/bgm.inc
extrn DOS_SETVECT:far
extrn _BGM_TIMERHOOK:far
    .data
extrn glb:byte
extrn Machine_State:word
extrn timerorg:dword
    .code _TEXT
extrn rtc_int_set:near

RTC_SLOT_BGM		equ 0

func _BGM_TIMER_INIT  ; _bgm_timer_init() {
	test	Machine_State,10h  ; PC/AT
	jnz	short @@INIT_PCAT

	in	AL,IMR
	mov	AH,0
	mov	glb.simr,AX

	CLI

	push	8
	push	seg _BGM_TIMERHOOK
	push	offset _BGM_TIMERHOOK
	call	DOS_SETVECT
	mov	word ptr timerorg+2,DX
	mov	word ptr timerorg,AX
	mov	AL,36h
	out	TIMER_SET,AL  ; 98
	mov	AX,glb.tval
	out	TIMER_CNT,AL  ; 98
	mov	AL,AH
	out	TIMER_CNT,AL  ; 98
	mov	AL,byte ptr glb.simr
	and	AL,not TIMERMASK
	out	IMR,AL  ; 98

	STI
	ret

@@INIT_PCAT:
	mov	AX,offset _BGM_TIMERHOOK
	mov	BX,RTC_SLOT_BGM
	call	rtc_int_set
	ret
endfunc  ; }

func _BGM_TIMER_FINISH  ; _bgm_timer_finish() {
	CLI
	test	Machine_State,10h  ; PC/AT
	jnz	short @@FIN_PCAT

	push	8
	push	word ptr timerorg+2
	push	word ptr timerorg
	call	DOS_SETVECT
	mov	AL,byte ptr glb.simr
	out	IMR,AL  ; 98

	STI
	ret

@@FIN_PCAT:
	mov	AX,0
	mov	BX,RTC_SLOT_BGM
	call	rtc_int_set
	ret
endfunc  ; }

end
