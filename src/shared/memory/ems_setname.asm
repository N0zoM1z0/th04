; Name an EMS handle, as master.lib's large-model ems_setname(handle, name).
; Far Pascal, RETF 6; returns the EMM status.

.8086

_TEXT segment word public 'CODE' use16
assume cs:_TEXT

public EMS_SETNAME

HANDLE_OFF equ 10
NAME_OFF   equ 6

EMS_SETNAME proc far
    push si
    mov si, sp
    push ds
    mov dx, ss:[si+HANDLE_OFF]
    lds si, dword ptr ss:[si+NAME_OFF]
    mov ax, 5301h             ; set handle name
    int 67h
    mov al, ah
    xor ah, ah
    pop ds
    pop si
    retf 6
EMS_SETNAME endp

even
_TEXT ends
end
