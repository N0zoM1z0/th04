; Clear the DOS keyboard buffer without reading input (INT 21h AX=0C00h), as
; master.lib's large-model dos_keyclear(). Far, no arguments.

.8086

_TEXT segment word public 'CODE' use16
assume cs:_TEXT

public DOS_KEYCLEAR

DOS_KEYCLEAR proc far
    mov ax, 0C00h
    int 21h
    retf
DOS_KEYCLEAR endp

_TEXT ends
end
