; Joystick state of master.lib's js_start()/js_sense() and TH04's input_sense().

.8086

_TEXT segment word public 'CODE' use16
_TEXT ends

_DATA segment word public 'DATA' use16
public js_bexist, _js_bexist
_js_bexist label word
js_bexist dw 0                ; nonzero once js_start() finds the sound board
_DATA ends

_BSS segment word public 'BSS' use16
public js_stat, _js_stat
_js_stat label word
js_stat dw ?, ?
_BSS ends

DGROUP group _DATA, _BSS
end
