; Set an interrupt vector and return the previous one, as master.lib's
; large-model dos_setvect(vector, handler). Far Pascal, RETF 6; returns the
; old handler in DX:AX. Preserves DS, BX and ES for assembly callers.

.8086

_TEXT segment word public 'CODE' use16
assume cs:_TEXT

public DOS_SETVECT

VECTOR_OFF  equ 10
HANDLER_OFF equ 6

DOS_SETVECT proc far
    push bp
    mov bp, sp
    push ds
    push bx
    push es
    mov al, [bp+VECTOR_OFF]
    lds dx, dword ptr [bp+HANDLER_OFF]
    mov ah, 35h               ; old vector -> ES:BX
    int 21h
    mov ah, 25h               ; new vector <- DS:DX
    int 21h
    mov ax, bx
    mov dx, es
    pop es
    pop bx
    pop ds
    pop bp
    retf 6
DOS_SETVECT endp

even
_TEXT ends
end
