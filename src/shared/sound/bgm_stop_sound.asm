; Stop the sound effect, as master.lib's bgm_stop_sound(). Far.

include src/shared/runtime/master_large.inc
include src/shared/sound/bgm.inc
extrn _BGM_BELL_ORG:far
    .data
extrn glb:byte
    .code _TEXT

func BGM_STOP_SOUND
	cmp	glb.effect,ON
	jne	short @@NOTPLAYING
	mov	glb.effect,OFF
	call	_BGM_BELL_ORG
	xor	AX,AX  ; BGM_COMPLETE
	ret
even
@@NOTPLAYING:
	mov	AX,BGM_NOT_PLAY
	ret
endfunc

end
