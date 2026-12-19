; Clear the PC-98 text screen with ESC [2J, as master.lib's large-model
; text_clear(). Far, no arguments; uses the fast console output INT 29h.

.8086

_TEXT segment word public 'CODE' use16
assume cs:_TEXT

public TEXT_CLEAR

TEXT_CLEAR proc far
    mov al, 27
    int 29h
    mov al, '['
    int 29h
    mov al, '2'
    int 29h
    mov al, 'J'
    int 29h
    retf
TEXT_CLEAR endp

even
_TEXT ends
end
