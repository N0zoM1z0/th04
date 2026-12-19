; master.lib's text-screen state (tx[data]): the far address of text VRAM,
; its width in characters, and whether the text layer is shown.

.8086

_TEXT segment word public 'CODE' use16
_TEXT ends

_DATA segment word public 'DATA' use16
public _TextVramAdr, TextVramAdr, _TextVramSeg, TextVramSeg
public _TextVramWidth, TextVramWidth, _TextShown, TextShown
TextVramAdr label dword
_TextVramAdr label dword
    dw 0
TextVramSeg label word
_TextVramSeg dw 0A000h
TextVramWidth label word
_TextVramWidth dw 80
TextShown label word
_TextShown dw 1
_DATA ends

DGROUP group _DATA
end
