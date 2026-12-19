; Allocate EMS pages for a byte count, as master.lib's large-model
; ems_allocate(len). Far Pascal, RETF 4; returns the handle, or 0 on error.

.8086

_TEXT segment word public 'CODE' use16
assume cs:_TEXT

public EMS_ALLOCATE

EMS_ALLOCATE proc far
    mov bx, sp
    mov cx, ss:[bx+4]
    mov bx, ss:[bx+6]
    shl cx, 1                 ; BX = pages of 16 KiB, rounded up
    rcl bx, 1
    shl cx, 1
    rcl bx, 1
    cmp cx, 1
    sbb bx, -1
    mov ah, 43h
    int 67h
    sub ah, 1
    sbb ax, ax
    and ax, dx
    retf 4
EMS_ALLOCATE endp

even
_TEXT ends
end
