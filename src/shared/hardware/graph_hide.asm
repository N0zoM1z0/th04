; Turn the PC-98 graphics display off through GRAPH BIOS 41h, as master.lib's
; large-model graph_hide(). Far, no arguments.

.8086

_TEXT segment word public 'CODE' use16
assume cs:_TEXT

public GRAPH_HIDE

GRAPH_HIDE proc far
    mov ah, 41h
    int 18h
    retf
GRAPH_HIDE endp

even
_TEXT ends
end
