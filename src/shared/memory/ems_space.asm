; Free EMS memory in bytes, as master.lib's large-model ems_space(). Far, no
; arguments; returns DX:AX, or 0 on error.

.8086

_TEXT segment word public 'CODE' use16
assume cs:_TEXT

public EMS_SPACE

EMS_SPACE proc far
    mov ah, 42h               ; unallocated pages -> BX
    int 67h
    xor dx, dx
    cmp ah, 0
    mov ax, dx
    jnz short space_done
    mov dx, bx                ; pages * 16 KiB
    shr dx, 1
    rcr ax, 1
    shr dx, 1
    rcr ax, 1
space_done:
    retf
EMS_SPACE endp

even
_TEXT ends
end
