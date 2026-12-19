; Detect the PC-98 sound board and set up its joystick port, as master.lib's
; large-model js_start(). Far, no arguments; returns and stores js_bexist.
; An absent board reads FFh from port 188h; up to 256 reads are tried.
; YM2203 register 7 then gets port A as input and port B as output.

.8086

extrn SOUND_I:near, SOUND_O:near

_DATA segment word public 'DATA' use16
extrn js_bexist:word
_DATA ends
DGROUP group _DATA

_TEXT segment word public 'CODE' use16
assume cs:_TEXT, ds:DGROUP

public JS_START

JS_START proc far
    mov cx, 256
    mov dx, 188h
detect_board:
    in al, dx
    inc al
    jnz short board_present
    loop detect_board

    xor ax, ax                ; no board
    jmp short start_done

board_present:
    pushf
    cli
    mov bh, 7
    call SOUND_I
    and al, 3Fh
    or al, 80h                ; register 7 bits 7..6 = 10
    mov bl, al
    call SOUND_O
    popf
    mov ax, 1

start_done:
    mov js_bexist, ax
    retf
JS_START endp

even
_TEXT ends
end
