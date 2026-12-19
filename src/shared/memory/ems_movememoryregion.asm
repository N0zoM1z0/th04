; EMM function 57h (move memory region), as master.lib's large-model
; ems_movememoryregion(block). Far Pascal, RETF 4; returns the EMM status.

.8086

_TEXT segment word public 'CODE' use16
assume cs:_TEXT

public EMS_MOVEMEMORYREGION

EMS_MOVEMEMORYREGION proc far
    push si
    mov si, sp
    push ds
    lds si, dword ptr ss:[si+6]
    mov ax, 5700h
    int 67h
    mov al, ah
    xor ah, ah
    pop ds
    pop si
    retf 4
EMS_MOVEMEMORYREGION endp

even
_TEXT ends
end
