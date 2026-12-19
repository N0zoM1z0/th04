; Stop joystick use, as master.lib's large-model js_end(): it only clears the
; DOS keyboard buffer. Far, no arguments.

.8086

extrn DOS_KEYCLEAR:far

_TEXT segment word public 'CODE' use16
assume cs:_TEXT

public JS_END

JS_END proc far
    call DOS_KEYCLEAR
    retf
JS_END endp

_TEXT ends
end
