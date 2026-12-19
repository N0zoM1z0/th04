; The machine type that master.lib's get_machine() detects (machine[data]).

.8086

_TEXT segment word public 'CODE' use16
_TEXT ends

_DATA segment word public 'DATA' use16
public _Machine_State, Machine_State
Machine_State label word
_Machine_State dw 0
_DATA ends

DGROUP group _DATA
end
