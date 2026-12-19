; Turn the PC-98 graphics display on through GRAPH BIOS 40h, as master.lib's
; large-model graph_show(). Far, no arguments.

.8086

_TEXT segment word public 'CODE' use16
assume cs:_TEXT

public GRAPH_SHOW

GRAPH_SHOW proc far
    mov ah, 40h
    int 18h
    retf
GRAPH_SHOW endp

even
_TEXT ends
end
