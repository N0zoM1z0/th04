; PC-98 keyboard beep switch, as master.lib's large-model keybeep module.
; Far, no arguments. Bit 5 of the BIOS byte 0000:0500 disables the beep.

.8086

_TEXT segment word public 'CODE' use16
assume cs:_TEXT

public KEY_BEEP_OFF, KEY_BEEP_ON

KEY_BEEP_OFF proc far
    xor ax, ax
    mov es, ax
    or byte ptr es:[0500h], 20h
    retf
KEY_BEEP_OFF endp

even

KEY_BEEP_ON proc far
    xor ax, ax
    mov es, ax
    and byte ptr es:[0500h], not 20h
    retf
KEY_BEEP_ON endp

even
_TEXT ends
end
