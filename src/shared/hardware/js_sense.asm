; Read the first PC-98 sound-board joystick, as master.lib's large-model
; js_sense() for TH04. Far, no arguments; returns the active-high state in AX
; (bits: back, forward, left, right, A, B). Unlike TH03's version it neither
; checks js_bexist nor writes js_stat; TH04's input_sense() does that.

.8086

extrn SOUND_O:near

_TEXT segment word public 'CODE' use16
assume cs:_TEXT

public SOUND_JOY, JS_SENSE, SAJOUT

; BL = YM2203 register 15 selection; returns the inverted register 14 in AL.
SOUND_JOY proc near
    mov bh, 0Fh
    call SOUND_O
    mov dx, 188h
    mov al, 0Eh
    out dx, al
    inc dx
    inc dx
    in al, dx
    not al
    ret
SOUND_JOY endp

even

JS_SENSE proc far
    pushf
    cli
    mov bl, 80h               ; joystick 1
    call SOUND_JOY
    and ax, 3Fh
    popf
    retf
JS_SENSE endp

even

; master.lib's port helper for other joystick kinds; TH04 never calls it.
SAJOUT proc near
    xchg dx, bx
    out dx, al
    xchg dx, bx
    in al, dx
    not al
    ret
SAJOUT endp

_TEXT ends
end
