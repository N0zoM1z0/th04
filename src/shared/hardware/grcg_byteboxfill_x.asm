; Fill a byte-aligned rectangle through the GRCG, as master.lib's large-model
; grcg_byteboxfill_x(x1, y1, x2, y2). Far Pascal, RETF 8. X is a VRAM byte
; column; Y is clipped to the graphics clip rectangle. The caller sets the
; GRCG color and mode. Each row is filled with word stores and at most one
; byte store at either end, from the bottom row upwards.

.186

_DATA segment word public 'DATA' use16
extrn ClipYT:word, ClipYH:word, ClipYT_seg:word
_DATA ends
DGROUP group _DATA

_TEXT segment word public 'CODE' use16
assume cs:_TEXT, ds:DGROUP

public GRCG_BYTEBOXFILL_X

X1_OFF equ 12
Y1_OFF equ 10
X2_OFF equ 8
Y2_OFF equ 6

box_return macro
    pop di
    retf 8
    even
endm

GRCG_BYTEBOXFILL_X proc far
    push di
    mov di, sp

    mov ax, ClipYT
    mov cx, ax
    mov bx, ss:[di+Y1_OFF]
    sub bx, ax
    jg short top_clipped
    xor bx, bx
top_clipped:
    mov ax, bx                ; ES = segment of the top row
    shl ax, 2
    add ax, bx
    add ax, ClipYT_seg
    mov es, ax

    mov ax, ClipYH
    mov dx, ss:[di+Y2_OFF]
    sub dx, cx
    cmp dx, ax
    jl short bottom_clipped
    mov dx, ax
bottom_clipped:
    sub dx, bx                ; DX = rows - 1
    jl short box_done

    mov ax, ss:[di+X1_OFF]
    mov bx, ss:[di+X2_OFF]
    sub bx, ax                ; BX = bytes - 1
    jl short box_done
    inc bx
    mov di, dx
    shl di, 2
    add di, dx
    shl di, 4
    add di, ax                ; DI = bottom row * 80 + x1
    lea dx, [bx+80]           ; back to the start of the row above
    mov ax, 0FFFFh
    test di, 1
    jnz short odd_start
    shr bx, 1
    jc short even_start_odd_length

    even
even_start_even_length:
    mov cx, bx
    rep stosw
    sub di, dx
    jnb short even_start_even_length
box_done:
    box_return

even_start_odd_length:
    mov cx, bx
    rep stosw
    stosb
    sub di, dx
    jnb short even_start_odd_length
    box_return

odd_start:
    shr bx, 1
    jc short odd_start_odd_length
    dec bx
    even
odd_start_even_length:
    mov cx, bx
    stosb
    rep stosw
    stosb
    sub di, dx
    jnb short odd_start_even_length
    box_return

odd_start_odd_length:
    mov cx, bx
    stosb
    rep stosw
    sub di, dx
    jnb short odd_start_odd_length
    box_return
GRCG_BYTEBOXFILL_X endp

_TEXT ends
end
