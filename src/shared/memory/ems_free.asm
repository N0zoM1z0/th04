; Release an EMS handle, as master.lib's large-model ems_free(handle).
; Far Pascal, RETF 2; returns the EMM status.

.8086

_TEXT segment word public 'CODE' use16
assume cs:_TEXT

public EMS_FREE

EMS_FREE proc far
    mov bx, sp
    mov dx, ss:[bx+4]
    mov ah, 45h
    int 67h
    mov al, ah
    xor ah, ah
    retf 2
EMS_FREE endp

even
_TEXT ends
end
