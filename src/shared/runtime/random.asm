; Return the next number of master.lib's linear congruential generator, as
; irand(). Far; returns 0 to 32767.

include src/shared/runtime/master_large.inc
    .data
extrn random_seed:dword
    .code _TEXT

	HI_MUL	equ 015ah
	LO_MUL	equ 4e35h


func IRAND  ; IRand() {
	mov	AX,LO_MUL
	mul	word ptr random_seed+2
	mov	CX,AX
	mov	AX,HI_MUL
	mul	word ptr random_seed
	add	CX,AX
	mov	AX,LO_MUL
	mul	word ptr random_seed
	add	AX,1
	adc	DX,CX
	mov	word ptr random_seed,AX
	mov	AX,DX
	mov	word ptr random_seed+2,AX
	and	AH,7fh
	ret
endfunc  ; }

end
