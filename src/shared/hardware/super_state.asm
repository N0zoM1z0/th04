; master.lib's sprite registry (superpa[data] and superpa[bss]): the work
; buffer, the number of registered patterns, the first free font character,
; and each pattern's data segment and size (height, width in bytes).

.8086

_TEXT segment word public 'CODE' use16
_TEXT ends

MAXPAT equ 512

_DATA segment word public 'DATA' use16
public super_buffer, _super_buffer
public super_patnum, _super_patnum
public super_charfree, _super_charfree
_super_buffer label word
super_buffer dw 0
_super_patnum label word
super_patnum dw 0
_super_charfree label word
super_charfree dw 0
_DATA ends

_BSS segment word public 'BSS' use16
public super_patdata, _super_patdata
public super_patsize, _super_patsize
_super_patdata label word
super_patdata dw MAXPAT dup (?)
_super_patsize label word
super_patsize dw MAXPAT dup (?)
_BSS ends

DGROUP group _DATA, _BSS
end
