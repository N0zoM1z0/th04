; Free the sprite patterns from a number on, as master.lib's
; super_cancel_pat(num). Far Pascal.

include src/shared/runtime/master_large.inc
include src/shared/hardware/super.inc
    .data
extrn super_patdata:word
extrn super_patnum:word
extrn super_patsize:word
    .code _TEXT
extrn HMEM_FREE:near

func SUPER_CANCEL_PAT  ; super_cancel_pat() {
	mov	BX,SP

	num	= (RETSIZE+0)*2

	xor	DX,DX  ;0
	mov	BX,SS:[BX+num]
	cmp	BX,super_patnum
	jae	short error

	mov	CX,BX
	shl	BX,1  ;near pointer
	mov	AX,super_patsize[BX]
	or	AX,AX
	jz	short error
	push	super_patdata[BX]
	_call	HMEM_FREE
	mov	super_patdata[BX],DX  ;0
	mov	super_patsize[BX],DX  ;0
	inc	CX
	cmp	CX,super_patnum
	jne	short skip
canceled:
	dec	super_patnum
	jz	short skip
	dec	BX
	dec	BX
	mov	CX,super_patdata[BX]
	jcxz	short canceled
	EVEN
skip:
	mov	AX,NoError
	clc
	ret	2
	EVEN
error:
	stc
	mov	AX,GeneralFailure
	ret	2
endfunc  ; }

end
