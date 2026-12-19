; Stop the music, as master.lib's bgm_stop_play(). Far.

include src/shared/runtime/master_large.inc
include src/shared/sound/bgm.inc
extrn _BGM_BELL_ORG:far
    .data
extrn glb:byte
    .code _TEXT

func BGM_STOP_PLAY
	cmp	glb.rflg,ON
	jne	short @@NOTPLAYING
	mov	glb.rflg,OFF
	call	_BGM_BELL_ORG
	xor	AX,AX  ; BGM_COMPLETE
	ret
even
@@NOTPLAYING:
	mov	AX,BGM_NOT_PLAY
	ret
endfunc

end
