; Standalone assembly declarations for the adjacent maintained body.
; TH04 pellet renderer pair.
;
; The top and bottom near routines share one symbolic assembler include. The
; EVEN byte between them belongs to this physical source owner but is not part
; of either logical function body.

.386
.model use16 large
locals

RES_Y = 400
ROW_SIZE = 80
PLANE_SIZE = 32000
PELLET_H = 8
PELLET_TOP_H = 6
PELLET_BOTTOM_H = 4
PELLET_BOTTOM_Y = (PELLET_H - PELLET_BOTTOM_H)

pellet_render_t struc
    PRT_left dw ?
    PRT_top dw ?
pellet_render_t ends
PRB_vram_offset equ 0
PRB_sprite_offset equ 2

extrn _pellets_render_count:word
extrn _pellets_render:byte
extrn _sPELLET:word
extrn _sPELLET_BOTTOM:word

TILE_TEXT segment word public 'CODE' use16
TILE_TEXT ends
main_01 group TILE_TEXT

TILE_TEXT segment word public 'CODE' use16
assume cs:main_01


; TH04_NATIVE_BODY
TILE_TEXT ends
end
