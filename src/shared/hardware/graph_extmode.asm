; Read and change the PC-9821 extended graphics mode through GRAPH BIOS 31h
; and 30h, as master.lib's large-model graph_extmode(modmask, bhal).
; Far Pascal, RETF 4. Without the extended GDC (0000:045C bit 6) it returns
; at once. A zero mask only reads; otherwise the masked bits of BH:AL are
; set, and the text layer, display area and cursor are restored.

.8086

_DATA segment word public 'DATA' use16
extrn TextShown:word
_DATA ends
DGROUP group _DATA

_TEXT segment word public 'CODE' use16
assume cs:_TEXT, ds:DGROUP

public GRAPH_EXTMODE

MODMASK_OFF equ 6
BHAL_OFF    equ 4

GRAPH_EXTMODE proc far
    xor ax, ax
    mov es, ax
    test byte ptr es:[045Ch], 40h
    jz short not_mate

    mov bx, sp
    mov cx, ss:[bx+MODMASK_OFF]
    mov dx, ss:[bx+BHAL_OFF]
    mov ah, 31h               ; get the extended mode
    int 18h
    mov ah, bh
    jcxz short ext_done       ; a zero mask only reads

    and dx, cx
    not cx
    and ax, cx
    or ax, dx
    mov cx, ax
    mov bh, ah
    mov ah, 30h               ; set the extended mode
    int 18h
    test TextShown, 1
    jz short text_hidden
    mov ah, 0Ch               ; show the text layer
    int 18h
text_hidden:
    test cl, 1
    jz short no_area
    mov ah, 0Eh               ; one display area
    xor dx, dx
    int 18h
no_area:
    test byte ptr es:[0711h], 1
    jz short cursor_hidden
    mov ah, 11h               ; show the cursor
    int 18h
cursor_hidden:
    mov ax, cx
ext_done:
not_mate:
    retf 4
GRAPH_EXTMODE endp

even
_TEXT ends
end
