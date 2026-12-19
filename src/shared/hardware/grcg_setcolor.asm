; GRCG mode and tile color, as master.lib's large-model grcg_setcolor module.
; GRCG_SETCOLOR(mode, color) is far Pascal (RETF 4): it writes the mode to
; port 7Ch and one tile byte per plane B, R, G, I to port 7Eh with interrupts
; off. GRCG_OFF turns the GRCG off.

.8086

_TEXT segment word public 'CODE' use16
assume cs:_TEXT

public GRCG_SETCOLOR, GRCG_OFF

MODE_OFF  equ 6
COLOR_OFF equ 4

GRCG_SETCOLOR proc far
    mov bx, sp
    mov al, ss:[bx+MODE_OFF]
    mov ah, ss:[bx+COLOR_OFF]
    mov dx, 7Eh
    pushf
    cli
    out 7Ch, al
    shr ah, 1                 ; B
    sbb al, al
    out dx, al
    shr ah, 1                 ; R
    sbb al, al
    out dx, al
    shr ah, 1                 ; G
    sbb al, al
    out dx, al
    shr ah, 1                 ; I
    sbb al, al
    out dx, al
    popf
    retf 4
GRCG_SETCOLOR endp

even

GRCG_OFF proc far
    xor al, al
    out 7Ch, al
    retf
GRCG_OFF endp

even
_TEXT ends
end
