; Copy from conventional memory to EMS, as master.lib's large-model
; ems_write(handle, offset, mem, len). Far Pascal, RETF 14; returns the EMM
; status. Restores the page frame afterwards.

.8086

_TEXT segment word public 'CODE' use16
assume cs:_TEXT

extrn EMS_MOVEMEMORYREGION:near, EMS_ENABLEPAGEFRAME:near

public EMS_WRITE

HANDLE_OFF equ 18
OFFS_OFF   equ 14
MEM_OFF    equ 10
LEN_OFF    equ 6
BLOCK      equ -18            ; EMM move descriptor

EMS_WRITE proc far
    push bp
    mov bp, sp
    sub sp, 18
    mov ax, [bp+LEN_OFF]
    mov dx, [bp+LEN_OFF+2]
    mov [bp+BLOCK], ax        ; region length
    mov [bp+BLOCK+2], dx
    mov byte ptr [bp+BLOCK+4], 0    ; conventional memory
    mov word ptr [bp+BLOCK+4+1], 0
    mov ax, [bp+MEM_OFF]
    mov [bp+BLOCK+4+3], ax
    mov ax, [bp+MEM_OFF+2]
    mov [bp+BLOCK+4+5], ax
    mov byte ptr [bp+BLOCK+11], 1    ; EMS
    mov ax, [bp+HANDLE_OFF]
    mov [bp+BLOCK+11+1], ax
    mov ax, [bp+OFFS_OFF]
    mov dx, ax
    and dh, 3Fh               ; offset within the 16 KiB page
    mov [bp+BLOCK+11+3], dx
    mov dx, [bp+OFFS_OFF+2]
    shl ax, 1                 ; logical page
    rcl dx, 1
    shl ax, 1
    rcl dx, 1
    mov [bp+BLOCK+11+5], dx
    push ss
    lea ax, word ptr [bp+BLOCK]
    push ax
    push cs                   ; master.lib's _call
    call EMS_MOVEMEMORYREGION
    push ax                   ; keep the result
    sub ax, ax
    push ax
    push cs
    call EMS_ENABLEPAGEFRAME
    pop ax
    mov sp, bp
    pop bp
    retf 14
EMS_WRITE endp

even
_TEXT ends
end
