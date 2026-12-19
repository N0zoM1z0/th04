; Write one 16-bit parameter to the PC-98 graphics GDC (port 0A0h), low byte
; first, as master.lib's gdc_outpw. Near helper for routines in this code
; segment; AX = parameter.

.8086

_TEXT segment word public 'CODE' use16
assume cs:_TEXT

public gdc_outpw

GDC_PARAM equ 0A0h

gdc_outpw proc near
    out GDC_PARAM, al
    mov al, ah
    jmp short $+2             ; I/O recovery time
    jmp short $+2
    out GDC_PARAM, al
    ret
gdc_outpw endp

_TEXT ends
end
