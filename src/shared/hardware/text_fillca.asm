; Fill the whole PC-98 text screen with one character and attribute, as
; master.lib's large-model text_fillca(chr, atrb). Far Pascal, RETF 4.
; The row count comes from the BIOS byte 0000:0712.

.8086

_DATA segment word public 'DATA' use16
extrn _TextVramSeg:word
_DATA ends
DGROUP group _DATA

_TEXT segment word public 'CODE' use16
assume cs:_TEXT, ds:DGROUP

public TEXT_FILLCA

CHR_OFF  equ 6
ATRB_OFF equ 4

TEXT_FILLCA proc far
    mov bx, bp
    mov bp, sp
    push di
    xor ax, ax
    mov es, ax
    mov al, es:[0712h]        ; rows - 1
    inc ax
    mov dx, ax
    shl dx, 1
    shl dx, 1
    add dx, ax
    mov cl, 4
    shl dx, cl                ; DX = rows * 80
    mov cx, dx
    mov es, _TextVramSeg
    xor di, di
    mov ax, [bp+CHR_OFF]
    rep stosw
    mov cx, dx
    mov di, 2000h             ; attribute plane
    mov ax, [bp+ATRB_OFF]
    rep stosw
    pop di
    mov bp, bx
    retf 4
TEXT_FILLCA endp

even
_TEXT ends
end
