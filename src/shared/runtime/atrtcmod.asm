; Call slots of the PC/AT real-time clock interrupt, as master.lib's
; atrtcmod with rtc_int_set. Near; the BGM driver uses it on PC/AT machines.

include src/shared/runtime/master_large.inc
extrn DOS_SETVECT:far
    .data
InSLot		dw	0
Slot		dw	2 dup (0)	; MAX_SLOT
org_rtc_mask	db	0
org_rtc_b	db	0
    .code _TEXT

RTC_IMR		equ 0a1h  ; slave IMR port
RTC_MASK	equ 1  ; RTC's interrupt mask bit
RTC_VECT	equ 70h  ; RTC periodic interrupt vector
RTC_INDEX	equ 70h  ; RTC index port
RTC_DATA	equ 71h  ; RTC data port

MAX_SLOT	equ 2
  ; #0 BGM
  ; #1 joystick

rtc_timerorg	dd	0

	public rtc_int_set
rtc_int_set	proc near
	cmp	BX,MAX_SLOT
	jae	short @@INT_SET_RET  ; foolproof
	shl	BX,1
	mov	Slot[BX],AX

	mov	AX,Slot[0]
	or	AX,Slot[2]
	add	AX,-1  ; cy=1 if nonzero
	sbb	AX,AX  ; AX=cy

	cmp	AX,InSLot
	je	short @@INT_SET_RET
	mov	InSLot,AX
	ja	short @@INT_SET

  ; free interrupt -----------------------------------
@@INT_FREE:
	CLI
	mov	AL,0bh  ; register B
	out	RTC_INDEX,AL
	mov	AL,org_rtc_b
	out	RTC_DATA,AL  ; restore periodic interrupt mask

if 0
	mov	AL,0ch  ; register C
	out	RTC_INDEX,AL
	in	AL,RTC_DATA  ; clear interrupt request
endif

	push	RTC_VECT
	push	word ptr CS:rtc_timerorg+2
	push	word ptr CS:rtc_timerorg
	call	DOS_SETVECT

	in	AL,RTC_IMR
	or	AL,org_rtc_mask
	out	RTC_IMR,AL
	STI
  ;jmp	short WAKEUP_DONE

@@INT_SET_RET:
	ret
	EVEN

  ; initialize interrupt -----------------------------
@@INT_SET:
	CLI

	push	RTC_VECT
	push	CS
	push	offset RTC_INT
	call	DOS_SETVECT
	mov	word ptr CS:rtc_timerorg+2,DX
	mov	word ptr CS:rtc_timerorg,AX
	mov	AH,0ah  ; register A
	mov	BX,0f004h  ; 4096 times per sec
	call	rtc_mod

	mov	AL,0bh  ; register B
	out	RTC_INDEX,AL
	in	AL,RTC_DATA
	mov	org_rtc_b,AL
	or	AL,40h  ; enable periodic interrupt
	mov	AH,AL
	mov	AL,0bh  ; register B
	out	RTC_INDEX,AL
	mov	AL,AH
	out	RTC_DATA,AL

	in	AL,RTC_IMR
	mov	AH,AL
	and	AL,not RTC_MASK
	out	RTC_IMR,AL
	xor	AL,AH
	mov	org_rtc_mask,AL
	STI

@@WAKEUP_DONE:
	CLI
	mov	AL,0ch  ; register C
	out	RTC_INDEX,AL
	in	AL,RTC_DATA  ; clear interrupt request
	STI
	ret
rtc_int_set	endp

rtc_mod proc near  ; in: AH=index,  BH=and mask, BL=or mask
	mov	AL,AH
	out	RTC_INDEX,AL
	in	AL,RTC_DATA
	and	AL,BH
	or	AL,BL
	xchg	AH,AL
	out	RTC_INDEX,AL
	xchg	AH,AL
	out	RTC_DATA,AL
	ret
rtc_mod endp

  ; --------------------------------------------------
RTC_INT proc far
	push	AX
	push	DS
	mov	AX,seg DGROUP
	mov	DS,AX
	CLD

	push	offset SlotEnd


  ; bgm slot
	cmp	Slot[0],0
	je	short @@SkipSlot0
	push	Slot[0]
@@SkipSlot0:
  ; joystick slot
	cmp	Slot[2],0
	je	short @@SkipSlot11
	push	Slot[2]
@@SkipSlot11:
	retn
	EVEN

SlotEnd:
	cmp	org_rtc_mask,0
	pop	DS
	jne	short @@SELF_EOI

	pop	AX
	jmp	dword ptr CS:rtc_timerorg
	EVEN

@@SELF_EOI:
	mov	AL,20h
	out	0a0h,AL  ; EOI to slave PIC
	out	020h,AL  ; EOI to master PIC

	mov	AL,0ch
	out	RTC_INDEX,AL
	in	AL,RTC_DATA  ; clear interrupt request
	mov	AL,0ch
	out	RTC_INDEX,AL
	in	AL,RTC_DATA  ; clear interrupt request

	pop	AX
	iret
RTC_INT endp

end
