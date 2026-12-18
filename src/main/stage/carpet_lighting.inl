void pascal near carpet_lighting_put_new(int cel, unsigned int target_level)
{
	#define _SI               	reinterpret_cast<uint8_t near *>(_SI)
	#define tile_image_vos    	reinterpret_cast<vram_offset_t __ds *>(_BX)
	#define tile_ring_bytewise	reinterpret_cast<uint8_t __ds*>(tile_ring)
	#define tile_x            	_DX

	// The original encodes its register-to-register instructions with the
	// other direction bit (89 C6 for MOV SI, AX), which TC4J's code
	// generator never selects but its inline assembler does. Those six
	// instructions are written as inline asm, as in dialog_face_unput_8()
	// and snd_load() (knowledge th04-dialog-render-hybrid-v394).

	// ZUN bloat: We don't use ES here?
	asm {
		push	ds;
		pop 	es;
	}

	// ZUN bloat: _SI = CARPET_LIGHTING_ANIM[cel];
	_BX = TILES_X;
	_AX = cel;
	asm { mul bx; }
	asm { mov si, ax; }
	_SI += FP_OFF(CARPET_LIGHTING_ANIM);

	// ZUN bloat: tile_image_vos = CARPET_TILE_IMAGE_VOS[target_level];
	_AX = target_level;
	static_assert(
		sizeof(CARPET_TILE_IMAGE_VOS[0][0]) ==
		(2 * sizeof(CARPET_LIGHTING_ANIM[0][0]))
	);
	asm { add bx, bx; }
	asm { mul bx; }
	_AX += FP_OFF(CARPET_TILE_IMAGE_VOS);
	asm { mov bx, ax; }

	asm { xor dx, dx; }
	_CX = TILES_X;
	column_loop: {
		asm { lodsb; }
		if(_AL == 1) {
			/// Set all tiles in the current column...
			/// --------------------------------------

			asm { mov di, dx; }
			static_assert(sizeof(tile_ring[0][0]) == 2);

			// Turbo C++ is too smart to emit this instruction for either
			// variables or pseudo-registers.
			asm { shl	di, 1; }

			_AX = *tile_image_vos;
			do {
				*reinterpret_cast<vram_offset_t near *>(
					&tile_ring_bytewise[_DI]
				) = _AX;
				_DI += sizeof(tile_ring[0]);
			} while(_DI < sizeof(tile_ring));
			/// ---------------------------------------

			/// …  and mark them for redrawing.
			/// -------------------------------

			asm { mov di, dx; }
			static_assert(sizeof(halftiles_dirty[0][0]) == 1);

			do {
				halftiles_dirty[0][_DI] = true;
				_DI += sizeof(halftiles_dirty[0]);
			} while(_DI < sizeof(halftiles_dirty));
			/// -------------------------------
		}
		tile_x++;
		tile_image_vos++;
		asm { loop column_loop; }
	}

	#undef tile_x
	#undef tile_ring_bytewise
	#undef tile_image_vos
	#undef _SI
}
