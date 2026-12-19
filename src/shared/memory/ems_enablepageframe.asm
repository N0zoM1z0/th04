; EMM function 70h/01h (page frame state), as master.lib's large-model
; ems_enablepageframe(enable). Far Pascal, RETF 2.
;
; master.lib addresses the argument through BP instead of SP, so it reads
; [BP+4] of the caller's frame. Kept as in the original.

.8086

_TEXT segment word public 'CODE' use16
assume cs:_TEXT

public EMS_ENABLEPAGEFRAME

EMS_ENABLEPAGEFRAME proc far
    mov bx, bp
    mov bx, ss:[bx+4]
    mov ax, 7001h
    int 67h
    retf 2
EMS_ENABLEPAGEFRAME endp

even
_TEXT ends
end
