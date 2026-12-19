; master.lib's packed-file (PAR) and buffered-file definitions (pf.inc).

; Buffered file
BFILE		struc
	b_hdl	dw	?	; DOS handle
	b_left	dw	?	; bytes left in the buffer
	b_pos	dw	?	; position in the buffer
	b_siz	dw	?	; buffer size
	b_buff	db	?	; buffer, of b_siz bytes
BFILE		ends

; Error numbers (pferrno)
	PFEZERO = 0		; none
	PFENOTOPEN = 1		; cannot open the file
	PFENOTFOUND= 2		; not in the archive
	PFENOMEM = 3		; out of memory
	PFERESERVE0 = 4		; reserved
	PFEUNKNOWN = 5		; unknown compression
	PFEILPFILE = 6		; not a PAR archive
	PFEILEXE = 7		; invalid EXE file
	PFEINTERNAL = 0ffh	; internal error

	BBUFSIZE equ	512	; default buffer size

	CR	equ	0dh
	LF	equ	0ah
	EOF	equ	-1

	clr	macro	reg
		xor	reg, reg
		endm

	chk	macro	reg
		or	reg, reg
		endm

; DOS function call
msdos	macro	req, param
	ifnb	<param>
		mov	ax, req * 256 + param
	else
		mov	ah, req
	endif
		int	21h
	endm

DisplayChar		equ	02h
DisplayString		equ	09h
SetInterruptVector	equ	25h
GetDate			equ	2ah
KeepProcess		equ	31h
GetInterruptVector	equ	35h
GetSetSwitch		equ	37h
CreateHandle		equ	3ch
OpenHandle		equ	3dh
CloseHandle		equ	3eh
ReadHandle		equ	3fh
WriteHandle		equ	40h
MoveFilePointer		equ	42h
IOCTL			equ	44h
DuplicateFileHandle	equ	45h
ForceDuplicateFileHandle equ	46h
AllocateMemory		equ	48h
FreeMemory		equ	49h
SetBlock		equ	4ah
EndProcess		equ	4ch
SetPSP			equ	50h
GetDOSarea		equ	52h
CopyPSP			equ	55h
GetSetDateTimeofFile	equ	57h
LockUnlock		equ	5ch
GetPSP			equ	62h

; Packed file
PFILE		struc
	pf_bf	dw	?	; segment of the BFILE
	pf_getc	dw	?	; near getc for pfgetc()
	pf_getx	dw	?	; near raw getc
	pf_size	dd	?	; packed size
	pf_read	dd	?	; bytes read (physical)
	pf_home	dd	?	; start in the archive
	pf_loc	dd	?	; logical position
	pf_osize dd	?	; original size
	pf_cnt	dw	?	; decompression work
	pf_ch	dw	?	; decompression work
	pf_key	db	?	; decryption key
PFILE		ends
