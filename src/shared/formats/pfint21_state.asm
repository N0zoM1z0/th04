; State of master.lib's INT 21h packed-file hook (pfint21[bss]): the archive
; name, the member open through the hook, its DOS handle, and the segment of
; the archive's directory that pfopen() searches.

.8086

_TEXT segment word public 'CODE' use16
_TEXT ends

_BSS segment word public 'BSS' use16
public parfilename, pfint21_pf, pfint21_handle, pfint21_entries
parfilename	db	128 dup (?)
pfint21_pf	dw	?
pfint21_handle	dw	?
pfint21_entries	dw	?
_BSS ends

DGROUP group _BSS
end
