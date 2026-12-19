; Load the palette of an RGB file into Palettes, as master.lib's
; palette_entry_rgb(fname). Far Pascal; returns NoError or an error code.

include src/shared/runtime/master_large.inc
extrn DOS_ROPEN:far
    .data
extrn Palettes:byte
    .code _TEXT

func PALETTE_ENTRY_RGB  ; palette_entry_rgb() {
	mov	BX,SP

	@@file_name = (RETSIZE+0)*2

if LDATA
	push	word ptr SS:[BX+@@file_name+2]
endif
	push	word ptr SS:[BX+@@file_name]
	call	DOS_ROPEN
	jc	short @@RETURN

	mov	BX,AX  ; file handle
	mov	DX,offset Palettes
	mov	CX,48
	mov	AH,03fh  ; read handle
	int	21h
	sbb	CX,CX

	push	BX
	mov	BX,48-1
@@SHIFTLOOP:
	mov	AL,byte ptr Palettes[BX]
	shl	AL,4
	or	byte ptr Palettes[BX],AL
	dec	BX
	jns	short @@SHIFTLOOP
	pop	BX

	mov	AH,03eh  ; close handle
	int	21h
	mov	AX,NoError
	jcxz	short @@RETURN
	mov	AX,InvalidData
	stc
@@RETURN:
	ret	DATASIZE*2
endfunc  ; }

end
