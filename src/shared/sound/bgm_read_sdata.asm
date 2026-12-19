; Load sound effects from an EFS file, as master.lib's
; bgm_read_sdata(fname). Far Pascal; returns NoError or an error code.

include src/shared/runtime/master_large.inc
include src/shared/sound/bgm.inc
extrn DOS_CLOSE:far
extrn DOS_READ:far
extrn DOS_ROPEN:far
extrn DOS_SEEK:far
extrn SMEM_RELEASE:far
extrn SMEM_WGET:far
    .data
extrn esound:byte
extrn glb:byte
    .code _TEXT

MRETURN macro
	pop	SI
	pop	DI
	leave
	ret	(DATASIZE*2)
	EVEN
endm

func BGM_READ_SDATA
	enter	4,0
	push	DI
	push	SI

	fname	= (RETSIZE+1)*2

	fbuf_seg= -2
	senum	= -4

if LDATA
	push	word ptr [BP+fname+2]
endif
	push	word ptr [BP+fname]
	call	DOS_ROPEN
	mov	SI,AX
	cmp	SI,FileNotFound
	jne	short @@OPENED
	mov	AX,BGM_FILE_ERR
	jmp	short @@RETURN
@@NOMEM:
	mov	AX,InsufficientMemory
@@RETURN:
	MRETURN

@@OPENED:
	push	AX
	push	0
	push	0
	push	2
	call	DOS_SEEK
	mov	DI,AX
	push	SI
	push	0
	push	0
	push	0
	call	DOS_SEEK
	push	DI
	call	SMEM_WGET
	jc	short @@NOMEM
	mov	[BP+fbuf_seg],AX
	push	SI
	push	AX
	push	CX
	push	DI
	call	DOS_READ
	mov	ES,[BP+fbuf_seg]
	mov	BX,AX
	mov	byte ptr ES:[BX],255
	push	SI
	call	DOS_CLOSE

	CLD

	mov	AX,glb.snum
	mov	[BP+senum],AX

	mov	BX,AX
	shl	BX,3  ; type SESOUND
  ;	mov	AX,word ptr esound[BX].sbuf
  ;	mov	word ptr esound[BX].sptr,AX
	mov	word ptr esound[BX].sptr,0
	mov	AX,word ptr esound[BX].sbuf+2
	mov	word ptr esound[BX].sptr+2,AX

	xor	DI,DI  ; dcnt
	xor	SI,SI
@@LOOP_TOP:
	mov	DS,[BP+fbuf_seg]
	ASSUME DS: NOTHING
@@TIL_NUMBER:
	lodsb
	cmp	AL,';'
	jne	short @@NO_COMMENT
@@COMMENT_SKIP:
	lodsb
	cmp	AL,0ffh
	je	short @@NUMBER_FOUND
	cmp	AL,0ah
	jne	short @@COMMENT_SKIP

@@NO_COMMENT:
	cmp	AL,'0'
	jb	short @@L01
	cmp	AL,'9'
	jbe	short @@NUMBER_FOUND
@@L01:
	cmp	AL,0ffh
	jne	short @@TIL_NUMBER
@@NUMBER_FOUND:
	xor	CX,CX  ; dat = 0;

	cmp	AL,'0'
	jb	short @@NUMBER_END
@@WHILE_NUMBER:
	cmp	AL,'9'
	ja	short @@NUMBER_END
	cmp	AL,0ffh
	je	short @@NUMBER_END

	sub	AL,'0'
	mov	DL,AL
	mov	DH,0

	mov	AX,CX  ; CX = CX * 10
	shl	AX,2
	add	AX,CX
	add	AX,AX
	add	AX,DX  ; .... + (c - '0') ;
	mov	CX,AX
	lodsb
	cmp	AL,'0'
	jae	short @@WHILE_NUMBER
@@NUMBER_END:

	push	seg DGROUP
	pop	DS
	ASSUME DS: DGROUP

	cmp	AL,0ffh
	je	short @@LOOP_BREAK

	mov	BX,glb.snum
	shl	BX,3
	mov	DX,BX
	les	BX,esound[BX].sptr
	mov	ES:[BX],CX  ; *esound[glb.senum].sptr = data
	mov	BX,DX
	add	word ptr esound[BX].sptr,2  ; esound[glb.senum].sptr++

	or	CX,CX  ; dat = SEND?
	je	short @@DAT_IS_SEND
	inc	DI  ; dcnt
	cmp	DI,SBUFMAX
	jne	short @@NOT_SBUFMAX
@@DAT_IS_SEND:
	mov	BX,glb.snum
	shl	BX,3
	les	BX,esound[BX].sptr
	xor	DI,DI  ; dcnt = 0;
	mov	ES:[BX],DI  ; *esound[glb.senum].sptr = SEND
	inc	glb.snum
	cmp	glb.snum,SMAX
	je	short @@LOOP_BREAK  ; break

  ; esound[glb.senum].sptr = esound[glb.senum].sbuf ;
	mov	BX,glb.snum
	shl	BX,3
  ;	mov	CX,word ptr esound[BX].sbuf
  ;	mov	word ptr esound[BX].sptr,CX
	mov	word ptr esound[BX].sptr,0
	mov	CX,word ptr esound[BX].sbuf+2
	mov	word ptr esound[BX].sptr+2,CX
@@NOT_SBUFMAX:
	cmp	AL,0ffh
	je	short @@LOOP_BREAK
	jmp	@@LOOP_TOP
@@LOOP_BREAK:

	mov	AX,glb.snum
	cmp	[BP+senum],AX
	mov	AX,BGM_FORMAT_ERR
	je	short @@FORMERR
	xor	AX,AX  ; BGM_COMPLETE
@@FORMERR:
	push	word ptr [BP+fbuf_seg]
	call	SMEM_RELEASE
	MRETURN
endfunc

end
