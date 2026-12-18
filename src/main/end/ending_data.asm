; Process names passed to GameExecl() by the three ending entry points.
;
; The original keeps one 'maine' string per ending function, right after the
; .STD data; the game-over path has its own fourth copy (_maine_binary).

.8086

_TEXT segment word public 'CODE' use16
_TEXT ends

_DATA segment word public 'DATA' use16
public _end_game_good_binary, _end_game_bad_binary, _end_extra_binary
_end_game_good_binary db 'maine', 0
_end_game_bad_binary  db 'maine', 0
_end_extra_binary     db 'maine', 0
_DATA ends

DGROUP group _DATA
end
