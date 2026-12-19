; Find or create the resident palette block in the DOS memory chain, as
; master.lib's respal_exist() and respal_create(). Both are far; they return
; the block's segment, or 0. The block is tagged 'pal98 grb' and owned by
; nobody.

include src/shared/runtime/master_large.inc
    .data
public ResPalID
ResPalID	db	'pal98 grb', 0
IDLEN EQU 10
extrn ResPalSeg:word
    .code _TEXT

_mcb_flg	equ	0
_mcb_owner	equ	1
_mcb_size	equ	3

func RESPAL_EXIST
	push	SI
	push	DI

	mov	AH, 52h
	int	21h
	CLD
	mov	BX, ES:[BX-2]
RSPEXIST_FIND:
		mov	ES,BX
		inc	BX
		mov	AX,ES:[_mcb_owner]
		or	AX,AX
		je	short RSPEXIST_SKIP
			mov	DI,10h
			mov	CX,IDLEN
			mov	SI,offset ResPalID
			repe cmpsb
			je	short RSPEXIST_FOUND
		RSPEXIST_SKIP:
		mov	AX,ES:[_mcb_size]
		add	BX,AX
	mov	AL,ES:[_mcb_flg]
	cmp	AL,'M'
	je	short RSPEXIST_FIND
RSPEXIST_NOTFOUND:
	mov	BX,0
RSPEXIST_FOUND:
	mov	AX,BX
	mov	ResPalSeg,AX

	pop	DI
	pop	SI
	ret
	EVEN
endfunc


func RESPAL_CREATE
	push	SI
	push	DI

if GAME ge 2
	nop
endif
	call	RESPAL_EXIST
	or	AX,AX
	mov	AX,2
	jnz	short RSPEXIST_IGNORE
RSPEXIST_CREATE:
	mov	AX,5800h
	int	21h
	mov	DX,AX

	mov	AX,5801h
	mov	BX,1
	int	21h
	mov	AH,48h
	mov	BX,4  ; 64/16
	int	21h
	mov	CX,0
	jc	short RSPEXIST_DAME
	mov	BX,CS
	cmp	BX,AX
	jnb	short RSPEXIST_ALLOC_OK
		mov	ES,AX
		mov	AH,49h
		int	21h

		mov	AX,5801h
		mov	BX,2
		int	21h

		mov	AH,48h
		mov	BX,4  ; 64/16
		int	21h
	RSPEXIST_ALLOC_OK:
	mov	CX,AX
	mov	ResPalSeg,AX

	dec	CX
	mov	ES,CX
	mov	AX,-1
	mov	ES:[_mcb_owner],AX
	inc	CX
	mov	ES,CX
	cld
	xor	DI,DI
	mov	SI,offset ResPalID
	mov	CX,IDLEN
	rep movsb
	xor	AX,AX
	stosw
	stosw
	stosw
	mov	CX,1

RSPEXIST_DAME:
	mov	AX,5801h
	mov	BX,DX
	int	21h
	mov	AX,CX

RSPEXIST_IGNORE:
	pop	DI
	pop	SI
	ret
endfunc

end
