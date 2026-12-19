; Detect a PC/AT compatible and its display into Machine_State, as
; master.lib's get_machine_at(). Far.

include src/shared/runtime/master_large.inc
    .data
IBMADSP	db	'$IBMADSP',0	; $DISP device names
IBMAFNT	db	'$IBMAFNT',0
EXENTRY	dd	0		; extension entry address
extrn Machine_State:word
    .code _TEXT
extrn GET_MACHINE_DOSBOX:near
extrn CHECK_MACHINE_FMR:near

FMR_AT	EQU	0000000010000000b
PCAT	EQU	0000000000010000b
PS55JP	EQU	0000000000000000b or PCAT
PS55US	EQU	0000000000000001b or PCAT
DOSVJP	EQU	0000000000000010b or PCAT
DOSVUS	EQU	0000000000000011b or PCAT
AXJP	EQU	0000000000000100b or PCAT
AXUS	EQU	0000000000000101b or PCAT
J3100JP	EQU	0000000000000110b or PCAT
J3100US	EQU	0000000000000111b or PCAT
DRDOSJP	EQU	0000000000001000b or PCAT
DRDOSUS	EQU	0000000000001001b or PCAT
MSDOSVJ	EQU	0000000000001010b or PCAT
MSDOSVU	EQU	0000000000001011b or PCAT

  ;		fedcba9876543210
JAPAN	EQU	0000000000000000b or PCAT
ENGLISH	EQU	0000000000000001b or PCAT
DOSVEX	EQU	0000000001000000b  ; DOS/V Extention
SUPERD	EQU	0000001000000000b  ; SUPERDRIVERS(32)

ANSISYS	EQU	0000000100000000b or PCAT  ; ANSI.SYS

func GET_MACHINE_AT  ; get_machine_at() {
	_call	CHECK_MACHINE_FMR
	jnz	short @@NOT_FMR
	mov	AX,FMR_AT
	jmp	@@GET_AT_MACHINE_EXIT
@@NOT_FMR:
	xor	BX,BX
	mov	AX,4F01h
	int	2Fh

	or	BX,BX
	je	short @@DOSV_OR_DRDOS_OR_AX


	push	ds
	mov	ax,0f000h
	mov	ds,ax
	mov	al,byte ptr ds:[0e010h]
	cmp	al,'T'  ; F000:E010 = 'TOSHIBA'
	jne	short @@MSDOSV
	xor	ax,ax
	mov	ds,ax
	mov	al,byte ptr ds:[04D0h]
	not	al
	and	al,00000001b  ; english flag check
	or	al,J3100JP
	xor	ah,ah
	pop	ds
	jmp	@@GET_AT_MACHINE_EXIT

@@MSDOSV:
	pop	ds
@@MSDOS2:
	mov	bx,MSDOSVJ
	jmp	short @@CHK_DBCS

@@DOSV_OR_DRDOS_OR_AX:
	xor	BX,BX
	mov	AX,5001h
	int	10h
	or	BL,BL
	je	short @@DOSV_OR_DRDOS


	mov	AX,AXJP
	cmp	bx,0051h
	jnz	@@ZUN1
	jmp     @@GET_AT_MACHINE_EXIT

@@ZUN1:
	or	ax,bx
	jmp     @@GET_AT_MACHINE_EXIT

@@DOSV_OR_DRDOS:
	mov	ax,3000h
	int	21h
	cmp	bh,0ffh
	je	@@MSDOS2  ; 0ffh=Microsoft
	and	bh,not 1  ; 0eeh=DR-DOS, 0efh=Novell DOS
	cmp	bh,0eeh
	jne	short @@DOSV
	mov	dl,DRDOSJP
	jmp	short @@CHK_DBCS

@@DOSV:  ; DOS/V or PS/55
	mov     ax,4900h
	pushf
	int	15h
	sbb	AX,AX
	popf
	test	AX,AX
	jz	@@ZUN2
	jmp	@@NOT_DOSV

@@ZUN2:
	or	bl,bl
	jz	@@ZUN3
	jmp	@@NOT_DOSV

@@ZUN3:
	mov	bx,DOSVJP  ; set DOS/V

@@CHK_DBCS:
	push	ds
	push	si
	xor	ax,ax
	mov	ds,ax
	mov	ax,6300h  ; get DBCS vector
	int	21h
	mov	ax,ds:[si]
	not	ax
	and	ax,01h
	or	bx,ax  ; bx = get_video_mode
	pop	si
	pop	ds



	pushf
	push	BX
	mov	AX,5010h
	int	15H
	cmp	AH,86h
	jnz	@@SUPPORTED
	xor	AX,AX  ; AX=0000(not support)
	jmp	short @@NOT_SUPPORT
@@SUPPORTED:
	mov	AX,ES:[BX+02h]  ; AX=0000(no Ext.) =0001(Ext.)
	and	AX,01
@@NOT_SUPPORT:
	pop	BX
	popf  ; DOSVEX=AX=0000:0000:0100:0000
	jc	short @@EXIST_CHK_SD  ;	       C    8    4    0
  ;	 AX=0000:0000:0000:0001
	ror	AL,1  ;	 AX=0000:0000:1000:0000
	ror	AL,1  ;	 AX=0000:0000:0100:0000
	or	AX,BX  ; AX = get_viodeo_mode
	test	AX,DOSVEX  ; DOS/V Extention?
	je	short @@EXIST_CHK_SD  ; go NO DOS/V EXTENSION

	mov	BX,AX
	mov	DX,offset IBMADSP  ; V-Text device name
	mov	AX,3D00h  ; '$IBMADSP'
	int	21h  ; open device
	jnc	short @@EXIST_IBMADSP
	xor	BX,DOSVEX  ; reset DOX/V EXTENSION
	mov	AX,BX
	jmp	short @@GET_AT_MACHINE_EXIT
@@EXIST_IBMADSP:
	push	BX
	mov	BX,AX
	mov	AH,3Eh
	int	21h  ;close device
	pop	BX
	mov	AX,BX
	jmp	short @@GET_AT_MACHINE_EXIT

  ; SUPERDRIVERS(32) CHECK
@@EXIST_CHK_SD:

	push	BX
	mov	DX,offset IBMAFNT  ; V-Text device name
	mov	AX,3D00h  ; '$IBMAFNT'
	int	21h  ; open device
	jc	@@ERR_EXIT_SD  ; Error(=SuperDrivers)

	push	AX
	mov	DX,offset EXENTRY  ; API Entry address
	mov	CX,04
	mov	BX,AX
	mov	AX,4402h
	int	21h  ; IOCTL read
	pop	AX

	pushf
	mov	BX,AX
	mov	AH,3Eh
	int	21h  ;close device
	popf

	jc	@@ERR_EXIT_SD

	mov	AX,50f1h
	call	EXENTRY
	or	AH,AH
	jnz	short @@ERR_EXIT_SD
	pop	BX
	or	BX,SUPERD  ; or SUPERDRIVERS(32)
	mov	AX,BX
	jmp	short @@GET_AT_MACHINE_EXIT

@@ERR_EXIT_SD:
	pop	BX
	mov	AX,BX
	jmp	short @@GET_AT_MACHINE_EXIT


@@NOT_DOSV:
	push	ds
	xor     ax,ax
	mov     ds,ax
	mov	ax,ds:[7Dh*4]
	or	ax,ds:[7Dh*4+2]
	pop	ds

	mov	ax,PS55JP
	jnz	short @@GET_AT_MACHINE_EXIT
	mov	ax,PS55US  ; PC-DOS

@@GET_AT_MACHINE_EXIT:
	mov	DX,AX


	mov	AX,01a00h
	xor	BX,BX
	xor	CX,CX
	int	2Fh
	mov	AH,AL
	cmp	AX,0ffffh
	jne	short @@NOT_ANSI_SYS
	and	AX,ANSISYS
	or	DX,AX
@@NOT_ANSI_SYS:
	mov	Machine_State,DX
	mov	AX,DX
	jmp	GET_MACHINE_DOSBOX  ; and its DOSBox check
endfunc  ; }

end
