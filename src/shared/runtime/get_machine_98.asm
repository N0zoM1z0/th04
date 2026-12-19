; Detect a PC-98 and its model into Machine_State, as master.lib's
; get_machine_98(). Far.

include src/shared/runtime/master_large.inc
    .data
EPSON_NOTES	db	0Dh	; PC286NoteE
		db	16h	; PC286NoteF
		db	20h	; PC386NoteA
		db	22h	; PC386NoteW
		db	27h	; PC386NoteAE
		db	2Ah	; PC386NoteWR
		db	2Eh	; PC386NoteAR
		db	36h	; PC486NoteAS
		db	3Fh	; PC486NoteAU
		db	00h	; end of data
extrn Machine_State:word
    .code _TEXT
extrn GET_MACHINE_DOSBOX:near
extrn CHECK_MACHINE_FMR:near

FMR_98	EQU	01000000b
PC9801	EQU	00100000b
NOTE98	EQU	00000001b or PC9801  ; 0:DeskTop	/ 1:Note
NOTE98_XOR EQU	00000001b
EPSON	EQU	00000010b or PC9801  ; 0:NEC		/ 1:EPSON
LINE480	EQU	00000100b or PC9801  ; 0:400line	/ 1:480line(MATE mode)
HIRESO	EQU	00001000b or PC9801  ; 0:Normal	/ 1:Hi-resorusion
COLOR	EQU	00010000b or PC9801  ; 0:Mono	/ 1:color

func GET_MACHINE_98  ; get_machine_98(void)
	_call	CHECK_MACHINE_FMR
	jnz	short @@NOT_FMR
	mov	AX,FMR_98
	jmp	short @@GET_AT_MACHINE_EXIT
@@NOT_FMR:


	xor	al,al  ; flag clear

	mov	dx,0fff7h
	mov	es,dx
	mov	dx,1827h
	cmp	dx,es:[0000h]
	jne	short @@EPSON_NORMAL
	or	al,HIRESO or EPSON
	jmp	short @@PC9821_CHK

@@EPSON_NORMAL:
	mov	dx,0fd80h
	mov	es,dx
	mov	dx,2a27h  ; Normal EPSON check
	cmp	dx,es:[0002h]
	jne	short @@NEC_MACHINE
	mov	ah,es:[0004h]
	mov	bx,offset EPSON_NOTES
	or	al,EPSON
@@LOOP_EPSON:
	mov	dl,ds:[bx]
	or	dl,dl
	je	short @@PC9821_CHK
	inc	bx
	cmp	ah,dl
	jne	@@LOOP_EPSON
@@EPSON_NOTE:
	or	al,NOTE98
	jmp	short @@PC9821_CHK

@@NEC_MACHINE:
	xor	bx,bx
	mov	es,bx

	or	al,byte ptr es:[501h]
	and	al,08h  ; Hireso flag check
	or	al,PC9801

	mov	dh,byte ptr es:[400h]
	and	dh,80h  ; Note flag check
	rol	dh,1
	or	al,dh
@@PC9821_CHK:
	mov	dh,byte ptr es:[045ch]
	and	dh,40h  ; PC-9821 flag heck
	ror	dh,1  ; dh >> 1
	ror	dh,1  ; dh >> 1
	ror	dh,1  ; dh >> 1
	ror	dh,1  ; dh >> 1
	or	al,dh
	xor	ah,ah
	xor	al,NOTE98_XOR
@@GET_AT_MACHINE_EXIT:
	mov	Machine_State,ax
	jmp	GET_MACHINE_DOSBOX  ; and its DOSBox check
endfunc

end
