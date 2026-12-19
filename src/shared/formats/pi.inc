; master.lib's PI image header (PiHeader, from macros.inc).

PiHeader STRUC
	comment_offset 	dw	?
	comment_segment	dw	?
	commentlen     	dw	?
	PI_mode        	db	?
	_n             	db	?	; aspect ratio
	_m             	db	?
	_plane         	db	?	; bits per pixel
	_machine      	db	4 dup (?)
	maexlen       	dw	?
	maex_offset   	dw	?
	maex_segment  	dw	?
	_xsize        	dw	?
	_ysize        	dw	?
	_palette      	db	48 dup (?)
PiHeader ENDS
