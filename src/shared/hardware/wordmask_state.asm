; Byte masks of the pixels from n on, as master.lib's wordmask[data].

.8086

_TEXT segment word public 'CODE' use16
_TEXT ends

_DATA segment word public 'DATA' use16
public BYTE_MASK
BYTE_MASK	DB	0ffh,7fh,3fh,1fh,0fh,07h,03h,01h
_DATA ends

DGROUP group _DATA
end
