; Detect DOSBox, as master.lib's get_machine_dosbox(). Far.

include src/shared/runtime/master_large.inc
    .data
extrn Machine_State:word
    .code _TEXT

DOSBOX	EQU	8000h

func GET_MACHINE_DOSBOX  ; get_machine_dosbox() {
	mov	AX,3306h
	int	21h
	cmp	AL,0ffh
	je	short DOS_OR_WINDOWS
	cmp	BX,3205h  ;  5.50: WindowsNT DOS BOX
	je	short IN_DOSBOX
	cmp	BL,10  ; 10.xx: OS/2 1.x
	je	short IN_DOSBOX
	cmp	BL,20  ; 20.xx: OS/2 2.x
	je	short IN_DOSBOX
	cmp	BL,30  ; 30.xx: OS/2 3.x
	je	short IN_DOSBOX
DOS_OR_WINDOWS:
	mov	AX,1600h
	int	2fh
	and	AL,7fh  ; nonzero: Win3.x 386Enhanced (or Win386)
	jz	short RAW_DOS
IN_DOSBOX:
	or	Machine_State,DOSBOX
RAW_DOS:
	mov	AX,Machine_State
	ret
endfunc  ; }

end
