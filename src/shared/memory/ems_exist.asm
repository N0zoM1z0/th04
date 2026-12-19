; Whether an EMS driver (EMMXXXX0) is installed, as master.lib's large-model
; ems_exist(). Far, no arguments; returns 1 or 0. Compares the device name at
; offset 0Ah of the INT 67h handler's segment.

.8086

_TEXT segment word public 'CODE' use16
assume cs:_TEXT

public EMS_EXIST

EMS_EXIST proc far
    push si
    push di
    push ds
    xor ax, ax
    mov es, ax
    mov es, word ptr es:[67h*4+2]
    mov di, 000Ah
    mov bx, cs
    mov ds, bx
    mov si, offset emm_device_name
    mov cx, 4
    repe cmpsw
    jne short no_driver
    inc ax
no_driver:
    pop ds
    pop di
    pop si
    retf
EMS_EXIST endp

emm_device_name db 'EMMXXXX0'

_TEXT ends
end
