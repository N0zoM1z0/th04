; Start and stop master.lib's beeper driver, as bgm_init(bufsiz) and
; bgm_finish(). bgm_init() detects the machine, allocates the score and
; sound buffers and installs the timer hook.

include src/shared/runtime/master_large.inc
include src/shared/sound/bgm.inc
include src/shared/hardware/super.inc
extrn BGM_SET_TEMPO:far
extrn BGM_STOP_PLAY:far
extrn BGM_STOP_SOUND:far
extrn GET_MACHINE:far
extrn HMEM_ALLOCBYTE:far
extrn HMEM_FREE:far
extrn _BGM_TIMER_FINISH:far
extrn _BGM_TIMER_INIT:far
    .data
extrn esound:byte
extrn glb:byte
extrn Machine_State:word
extrn mem_AllocID:word
extrn part:byte
    .code _TEXT

MRETURN macro
	pop	DI
	pop	SI
	leave
	ret	2
	EVEN
endm

func BGM_INIT  ; bgm_init() {
	push	BP
	mov	BP,SP
	sub	SP,2
	push	SI
	push	DI
	@@bsize	= (RETSIZE+1)*2
	@@bsize2	= -2

	call	GET_MACHINE

	cmp	glb.init,0
	je	short B_INIT_NOTINITIALIZED1
	xor	AX,AX  ; BGM_COMPLETE
	MRETURN

B_INIT_NOTINITIALIZED1:
  ;bsize2 = bufsiz;
	mov	DX,[BP+@@bsize]
	mov	[BP+@@bsize2],DX
	or	DX,DX
	jg	short B_INIT_SETBUFSIZE
	mov	word ptr [BP+@@bsize2],BUFMAX
B_INIT_SETBUFSIZE:
	mov	AX,[BP+@@bsize2]
	mov	glb.bufsiz,AX

	mov	DI,offset part
B_INIT_ALLOCATEMBUF:
  ;if ((part[cnt].mbuf = MK_FP(hmem_allocbyte(bsize2),0)) == NULL)
	mov	mem_AllocID,MEMID_bgm
	push	word ptr [BP+@@bsize2]
	call	HMEM_ALLOCBYTE
	mov	word ptr [DI].mbuf+2,AX
	mov	word ptr [DI].mbuf,0
	jnc	short B_INIT_MBUFALLOCATED
	mov	AX,BGM_OVERFLOW
	MRETURN
B_INIT_MBUFALLOCATED:
	add	DI,type SPART
	cmp	DI,offset part + (type SPART * PMAX)
	jne	short B_INIT_ALLOCATEMBUF

	mov	DI,offset esound
B_INIT_ALLOCATESBUF:
  ;if ((esound[cnt].sbuf = MK_FP(hmem_allocbyte(SBUFMAX * sizeof(uint) + 1),0)) == NULL)
	mov	mem_AllocID,MEMID_efs
	push	(SBUFMAX * 2)+1
	call	HMEM_ALLOCBYTE
	mov	word ptr [DI].sbuf+2,AX
	mov	word ptr [DI].sbuf,0
	jnc	short B_INIT_SBUFALLOCATED
	push	word ptr [DI].mbuf+2
	mov	word ptr [DI].mbuf+2,0
	call	HMEM_FREE
	mov	AX,BGM_OVERFLOW
	MRETURN
B_INIT_SBUFALLOCATED:
	add	DI,type SESOUND
	cmp	DI,offset esound + (type SESOUND * SMAX)
	jne	short B_INIT_ALLOCATESBUF

  ;BGMOFF
	mov	glb.rflg,OFF
	mov	glb.mnum,0
	mov	glb.mcnt,0
	mov	glb.pnum,PMAX
	mov	glb.pcnt,0
	mov	glb.fin,0
	mov	glb.repsw,ON
	mov	glb.tcnt,0
	mov	glb.buflast,0

	CLD

	mov	CX,MMAX
	mov	DI,offset glb.mtp
	push	DS
	pop	ES
	mov	AX,DEFTEMPO
	rep 	stosw
	mov	glb.effect,OFF
	mov	glb.snum,0
	mov	glb.scnt,0
	mov	glb.music,ON
	mov	glb.sound,ON
  ;glb.clockbase = ((ulong)TVAL1ms * 120UL);
	test	Machine_State,10h  ; PC/AT
	jz	short B_INIT_PC98
	mov	AX,TVALATORG_RTC
	jmp	short B_INIT_SET_CLOCKBASE
B_INIT_PC98:
	xor	AX,AX
	mov	ES,AX
	test	byte ptr ES:[0501H],80h
	mov	AX,TVAL8ORG
	jnz	short B_INIT_CLOCK8MHZ
	mov	AX,TVAL10ORG
B_INIT_CLOCK8MHZ:
B_INIT_SET_CLOCKBASE:
	and	AX,0fffeh
	mov	DX,DEFTEMPO
	mul	DX
	mov	word ptr glb.clockbase+2,DX
	mov	word ptr glb.clockbase,AX

	push	DEFTEMPO
	call	BGM_SET_TEMPO

	mov	BX,offset part.mbuf
	xor	DX,DX
	xor	AX,AX
B_INIT_BUFFERCLEARLOOP:
	les	DI,[BX]
	mov	CX,glb.bufsiz
	shr	CX,1
	rep	stosw
	adc	CX,CX
	rep	stosb
	add	BX,type SPART
	inc	DX
	cmp	DX,PMAX
	jl	short B_INIT_BUFFERCLEARLOOP

	call	_BGM_TIMER_INIT

	test	Machine_State,10h  ; PC/AT
	jz	short B_INIT_PC98_2
B_INIT_PCAT_2:
	mov	AX,TVALATORG/2
	mov	CX,AX
	mov	AL,0b6h
	out	BEEP_MODE_AT,AL  ; AT
	mov	AL,CL
	out	BEEP_CNT_AT,AL  ; AT
	mov	AL,CH
	out	BEEP_CNT_AT,AL  ; AT
	jmp	short B_INIT_DONE
	EVEN

B_INIT_PC98_2:
  ;bgm_bell_mode(3, (INPB( CLOCK_CHK ) & 0x20) ? 998 : 1229);
	xor	AX,AX
	mov	ES,AX
	test	byte ptr ES:[0501H],80h
	mov	AX,TVAL8ORG/2
	jnz	short B_INIT_CLOCK8MHZ_2
	mov	AX,TVAL10ORG/2
B_INIT_CLOCK8MHZ_2:
	mov	CX,AX
  ;OUTB(BEEP_MODE, ((mode & 0x03) << 1) | 0x70);
	mov	AL,3
	shl	AL,1
	or	AL,70h
	mov	DX,BEEP_MODE
	out	DX,AL  ; 98
  ;OUTB(BEEP_CNT, spval & 0x00ff);
	mov	AL,CL
	mov	DX,BEEP_CNT
	out	DX,AL  ; 98
  ;OUTB(BEEP_CNT, spval >> 8);
	mov	AL,CH
	out	DX,AL  ; 98

B_INIT_DONE:
	mov	glb.init,TRUE
	xor	AX,AX  ; BGM_COMPLETE
	MRETURN
endfunc  ; }

func BGM_FINISH  ; bgm_finish() {
	push	SI
	cmp	glb.init,0
	je	short @@NOTINITIALIZED2
	call	BGM_STOP_PLAY
	call	BGM_STOP_SOUND
	call	_BGM_TIMER_FINISH
	mov	glb.init,0
@@NOTINITIALIZED2:

	mov	SI,offset part
@@FREEMBUF:
	mov	AX,word ptr [SI].mbuf+2
	cmp	AX,0
	je	short @@NOMBUF
	push	AX
	call	HMEM_FREE
	mov	word ptr [SI].mbuf+2,0
@@NOMBUF:
	add	SI,type SPART
	cmp	SI,offset part+(type SPART*PMAX)
	jne	short @@FREEMBUF

	mov	SI,offset esound
@@FREESBUF:
  ;if (esound[cnt].sbuf != NULL)
	mov	AX,word ptr [SI].sbuf+2
	cmp	AX,0
	je	short @@NOSBUF
	push	AX
	call	HMEM_FREE
	mov	word ptr [SI].sbuf+2,0
@@NOSBUF:
	add	SI,type SESOUND
	cmp	SI,offset esound+(type SESOUND*SMAX)
	jne	short @@FREESBUF

	pop	SI
	ret
endfunc  ; }

end
