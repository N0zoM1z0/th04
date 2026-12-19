; YM2203 (OPN) register access on the PC-98 sound board, as master.lib's
; soundio module. Near helpers for the joystick routines in the same code
; segment. BH = register; SOUND_O writes BL, SOUND_I returns the value in AL.
; Both wait for the busy flag (status port 188h bit 7) before each access.

.8086

_TEXT segment word public 'CODE' use16
assume cs:_TEXT

public SOUND_O, SOUND_I

OPN_ADDRESS_PORT equ 188h

wait_ready macro
    local busy
busy:
    in al, dx
    test al, 80h
    jnz short busy
endm

SOUND_O proc near
    mov dx, OPN_ADDRESS_PORT
    wait_ready
    mov al, bh
    out dx, al
    wait_ready
    inc dx                    ; data port 18Ah
    inc dx
    mov al, bl
    out dx, al
    ret
SOUND_O endp

SOUND_I proc near
    mov dx, OPN_ADDRESS_PORT
    wait_ready
    mov al, bh
    out dx, al
    wait_ready
    inc dx                    ; data port 18Ah
    inc dx
    in al, dx
    ret
SOUND_I endp

_TEXT ends
end
