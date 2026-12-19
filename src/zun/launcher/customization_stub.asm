; Outer ZUN.COM help display and in-place inner COM relocation.
; build_zun_composite.py writes the COMCSTM header at the start of the program.
; DOS loads it at PSP:0100, so its fields have fixed offsets.

.8086
.model tiny

HEADER_USAGE_START equ 103h
HEADER_USAGE_SIZE equ 105h
HEADER_PROGRAM_SIZE equ 107h

.code
org 100h

start:
    cmp byte ptr ds:80h, 0
    jz short relocate_inner
    mov ax, word ptr ds:82h
    cmp ax, 3F2Dh
    jz short print_usage
    cmp ax, 0D3Fh
    jnz short relocate_inner

print_usage:
    mov bx, 1
    mov dx, word ptr ds:[HEADER_USAGE_START]
    mov cx, word ptr ds:[HEADER_USAGE_SIZE]
    mov ah, 40h
    int 21h
    mov ax, 4C00h
    int 21h

relocate_inner:
    mov di, 100h
    push di
    mov si, word ptr ds:[HEADER_USAGE_START]
    add si, word ptr ds:[HEADER_USAGE_SIZE]
    mov cx, word ptr ds:[HEADER_PROGRAM_SIZE]
    inc cx
    shr cx, 1
    rep movsw
    mov ax, cx
    mov si, ax
    mov di, ax
    ret

end start
