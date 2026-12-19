; Seed of master.lib's irand() (rand[data]).

.8086

_TEXT segment word public 'CODE' use16
_TEXT ends

_DATA segment word public 'DATA' use16
public random_seed, _random_seed
_random_seed label dword
random_seed dd 1
_DATA ends

DGROUP group _DATA
end
