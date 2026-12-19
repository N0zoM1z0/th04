; Set the graphics clip rectangle, as master.lib's large-model
; grc_setclip(xl, yt, xr, yb). Far Pascal, RETF 8. Orders and clamps both
; ranges to the VRAM size and derives the row segment and offset helpers.
; Returns 1, or 0 when a range lies wholly outside the screen.

.186

_DATA segment word public 'DATA' use16
extrn graph_VramWidth:word, graph_VramLines:word, graph_VramSeg:word
extrn ClipXL:word, ClipXW:word, ClipXR:word
extrn ClipYT:word, ClipYH:word, ClipYB:word
extrn ClipYT_seg:word, ClipYB_adr:word
_DATA ends
DGROUP group _DATA

_TEXT segment word public 'CODE' use16
assume cs:_TEXT, ds:DGROUP

public GRC_SETCLIP

XL_OFF equ 12
YT_OFF equ 10
XR_OFF equ 8
YB_OFF equ 6

GRC_SETCLIP proc far
    push bp
    mov bp, sp

    mov ax, [bp+XL_OFF]
    mov bx, [bp+XR_OFF]
    test ax, bx               ; both negative?
    js short clip_error
    cmp ax, bx
    jl short x_ordered
    xchg ax, bx
x_ordered:
    cmp ax, 8000h             ; AX = max(AX, 0)
    sbb dx, dx
    and ax, dx
    mov cx, graph_VramWidth
    shl cx, 3
    dec cx
    sub bx, cx                ; BX = min(BX, width * 8 - 1)
    sbb dx, dx
    and bx, dx
    add bx, cx
    sub bx, ax
    jl short clip_error
    mov ClipXL, ax
    mov ClipXW, bx
    add ax, bx
    mov ClipXR, ax

    mov ax, [bp+YT_OFF]
    mov bx, [bp+YB_OFF]
    test ax, bx
    js short clip_error
    cmp ax, bx
    jl short y_ordered
    xchg ax, bx
y_ordered:
    cmp ax, 8000h
    sbb dx, dx
    and ax, dx
    mov cx, graph_VramLines
    dec cx
    sub bx, cx                ; BX = min(BX, lines - 1)
    sbb dx, dx
    and bx, dx
    add bx, cx
    sub bx, ax
    jl short clip_error
    mov ClipYT, ax
    mov cx, ax
    mov ClipYH, bx
    add ax, bx
    mov ClipYB, ax
    mov ax, graph_VramWidth
    xchg ax, bx
    mul bx
    mov ClipYB_adr, ax        ; VRAM offset of the bottom row
    mov ax, bx
    shr ax, 4
    mul cx
    add ax, graph_VramSeg
    mov ClipYT_seg, ax        ; segment of the top row
    mov ax, 1
    pop bp
    retf 8

clip_error:
    xor ax, ax
    pop bp
    retf 8
GRC_SETCLIP endp

even
_TEXT ends
end
