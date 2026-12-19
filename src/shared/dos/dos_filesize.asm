; Size of an open DOS file handle, as master.lib's large-model dos_filesize().
; Far Pascal ABI: one handle argument, RETF 2. Returns the size in DX:AX and
; restores the handle's position; on error DX:AX = -1 with CF set.

.8086

_TEXT segment word public 'CODE' use16
assume cs:_TEXT

public DOS_FILESIZE

HANDLE_OFF equ 4

DOS_FILESIZE proc far
    mov bx, sp
    mov bx, ss:[bx+HANDLE_OFF]
    mov ax, 4201h             ; current position
    xor cx, cx
    mov dx, cx
    int 21h
    jc short size_fault

    push si
    push di
    push ax
    push dx
    xor dx, dx
    mov ax, 4202h             ; end of file; CX is still 0
    int 21h
    mov si, ax
    mov di, dx
    pop cx
    pop dx
    mov ax, 4200h             ; back to the saved position
    int 21h
    mov ax, si
    mov dx, di
    pop di
    pop si
    retf 2

size_fault:
    neg ax                    ; invalid handle: DX:AX = -1, CF = 1
    sbb dx, dx
    retf 2
DOS_FILESIZE endp

even
_TEXT ends
end
