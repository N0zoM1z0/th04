; Text-screen state of master.lib's tx[data] that TH04's assembly uses.
; TextShown is 1 while the text layer is displayed.

.8086

_TEXT segment word public 'CODE' use16
_TEXT ends

_DATA segment word public 'DATA' use16
public TextShown, _TextShown
TextShown label word
_TextShown dw 1
_DATA ends

DGROUP group _DATA
end
