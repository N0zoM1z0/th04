; Write one character with an attribute to the PC-98 text screen, as
; master.lib's large-model text_putca(x, y, chr, atrb). Far Pascal, RETF 8.

    .8086
    .model use16 large SHARED
    .data
    extrn _TextVramSeg:word
    .code _TEXT

public TEXT_PUTCA

TEXT_PUTCA proc far
    mov dx, bp
    mov bp, sp
    mov cx, di

    ; Far return address: atrb at [BP+4], chr at [BP+6],
    ; y at [BP+8], and x at [BP+10].
    mov ax, ss:[bp+8]
    mov di, ax
    shl ax, 1
    shl ax, 1
    add di, ax
    shl di, 1
    add di, _TextVramSeg
    mov es, di
    mov di, ss:[bp+10]
    shl di, 1

    mov ax, ss:[bp+6]
    mov bx, ss:[bp+4]

    mov bp, dx

    ; Convert a Shift-JIS lead/trail pair to the JIS cell when needed.
    ; ANK and right-half bytes use the original value directly.
    or ah, ah
    jz short text_putca_ank_or_right
    cmp ah, 080h
    jb short text_putca_jis
text_putca_kanji:
    shl ah, 1
    cmp al, 09Fh
    jnb short text_putca_kanji_skip
    cmp al, 080h
    adc ax, 0FEDFh
text_putca_kanji_skip:
    sbb ax, 0DFFEh
    and ax, 07F7Fh

text_putca_jis:
    xchg ah, al
    sub al, 020h
    mov es:[di+2000h], bx
    stosw
    or al, 080h

text_putca_ank_or_right:
    mov es:[di+2000h], bx
    stosw

    mov di, cx
    retf 8
TEXT_PUTCA endp

end
