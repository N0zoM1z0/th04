; The BFNT file signature that master.lib's font loaders check (bfnt_id[data]).

.8086

_TEXT segment word public 'CODE' use16
_TEXT ends

_DATA segment word public 'DATA' use16
public BFNT_ID, _BFNT_ID
_BFNT_ID label byte
BFNT_ID db 'BFNT', 01Ah
    db 0
_DATA ends

DGROUP group _DATA
end
