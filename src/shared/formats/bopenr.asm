; Open a file for buffered reading, as master.lib's bopenr(fname). Far
; Pascal; returns the segment of its BFILE, or 0.

include src/shared/runtime/master_large.inc
include src/shared/hardware/super.inc
include src/shared/formats/pf.inc
    .data
extrn bbufsiz:word
extrn mem_AllocID:word
extrn pferrno:word
    .code _TEXT
extrn DOS_ROPEN:near
extrn HMEM_ALLOCBYTE:near
extrn HMEM_FREE:near

func BOPENR  ; bopenr() {
	push	BP
	mov	BP,SP

  ;arg	fname:dataptr
	fname = (RETSIZE+1)*2

	mov	mem_AllocID,MEMID_bfile
	mov	AX,bbufsiz
	add	AX,size BFILE
	push	AX
	_call	HMEM_ALLOCBYTE
	jc	short @@_nomem

	mov	ES,AX

if LDATA
	push	word ptr [BP+fname+2]
endif
	push	word ptr [BP+fname]
	_call	DOS_ROPEN
	jc	short @@_cantopen

	mov	ES:[b_hdl],AX
	mov	ES:[b_left],0
	mov	AX,bbufsiz
	mov	ES:[b_siz],AX

	mov	AX,ES
	pop	BP
	ret	(DATASIZE)*2

@@_nomem:
	mov	byte ptr pferrno,PFENOMEM
	jmp	short @@_error
@@_cantopen:
	push	ES
	_call	HMEM_FREE
	mov	byte ptr pferrno,PFENOTOPEN
@@_error:
	clr	AX
	pop	BP
	ret	(DATASIZE)*2
endfunc  ; }

end
