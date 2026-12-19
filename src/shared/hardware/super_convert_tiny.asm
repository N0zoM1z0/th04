; Convert a registered sprite pattern into master.lib's tiny format, as the
; large-model super_convert_tiny(num). Far Pascal, RETF 2. The pattern is
; rewritten as one mask-and-plane block per color it uses (at most 4), each
; headed by a word with the inverted color in its high nibble, and copied
; back over the pattern data through super_buffer. Returns NoError (0) with
; CF clear, or InvalidData with CF set for a missing pattern or too many
; colors.

.8086

NO_ERROR     equ 0
INVALID_DATA equ -13
MAX_COLOR    equ 4

_DATA segment word public 'DATA' use16
extrn super_buffer:word, super_patnum:word
extrn super_patdata:word, super_patsize:word
_DATA ends
DGROUP group _DATA

_TEXT segment word public 'CODE' use16
assume cs:_TEXT, ds:DGROUP

public SUPER_CONVERT_TINY

NUM_OFF equ 6

SUPER_CONVERT_TINY proc far
    push bp
    mov bp, sp
    push ds
    push si
    push di
    xor di, di
    mov ax, MAX_COLOR
    push ax                   ; colors left

    mov bx, [bp+NUM_OFF]
    cmp bx, super_patnum
    jae short no_pattern
    shl bx, 1
    mov cx, super_patdata[bx]
    jcxz short no_pattern
    mov ax, super_patsize[bx]
    mul ah
    mov bp, ax                ; BP = plane size
    mov es, super_buffer
    mov ds, cx
    mov bh, 0FFh              ; BH = color, from 15 down

color_loop:
    xor si, si
    mov ax, bx
    not ax
    mov al, 80h
    and ah, 0Fh
    stosw
    mov cx, bp
    shr cx, 1
    rep movsw                 ; mask
    sub di, bp
    mov bl, 4                 ; planes
    mov cx, bp
    shr cx, 1
    even
plane_loop:
    ror bh, 1
    sbb dx, dx
and_loop:
    lodsw
    xor ax, dx
    and es:[di], ax
    inc di
    inc di
    loop and_loop
    sub di, bp
    mov cx, bp
    shr cx, 1
    dec bl
    jnz short plane_loop

    lea dx, [di-2]            ; keep the block only if a pixel is left
    xor ax, ax
    repe scasw
    mov di, dx
    jz short next_color
    lea di, [di+bp+2]
    pop ax
    dec ax
    push ax
    js short too_many_colors
next_color:
    sub bh, 11h
    jnc short color_loop

    mov cx, di                ; copy back over the pattern data
    shr cx, 1
    push ds
    push es
    pop ds
    pop es
    xor ax, ax
    mov di, ax
    mov si, ax
    rep movsw
    stosw                     ; terminator
    clc
    mov ax, NO_ERROR
    jmp short convert_return

too_many_colors:
no_pattern:
    mov ax, INVALID_DATA
    stc
convert_return:
    pop di                    ; drop the counter
    pop di
    pop si
    pop ds
    pop bp
    retf 2
SUPER_CONVERT_TINY endp

even
_TEXT ends
end
