; Reset a part to its start, as master.lib's _bgm_pinit(part).

include src/shared/runtime/master_large.inc
include src/shared/sound/bgm.inc
    .data
extrn glb:byte
    .code _TEXT

func _BGM_PINIT
	mov	BX,SP
	part2	= (RETSIZE+0)*2
	mov	DX,SS:[BX+part2]
  ;part2->ptr = part2->mbuf + glb.track[glb.mcnt - 1];
	mov	BX,glb.mcnt
	dec	BX
	shl	BX,1
	mov	AX,glb.track[BX]
	mov	BX,DX
	add	AX,word ptr [BX].SPART.mbuf
	mov	word ptr [BX].SPART.pptr,AX
	mov	AX,word ptr [BX].SPART.mbuf+2
	mov	word ptr [BX].SPART.pptr+2,AX
	mov	[BX].SPART.oct,DEFOCT
	mov	[BX].SPART.note,REST
	mov	AX,DEFLEN
	mov	[BX].SPART.dflen,AX
	mov	[BX].SPART.len,AX
	mov	[BX].SPART.lcnt,DEFLCNT
	mov	[BX].SPART.tnt,OFF
	ret	2
endfunc

end
