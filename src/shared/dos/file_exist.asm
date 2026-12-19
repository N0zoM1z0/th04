; Whether a file can be opened for reading, as master.lib's large-model
; file_exist(). Far Pascal ABI: one far filename, RETF 4. Returns 1 or 0.
; The temporary handle from DOS_ROPEN is closed again.

.8086

extrn DOS_ROPEN:far

_TEXT segment word public 'CODE' use16
assume cs:_TEXT

public FILE_EXIST

FILENAME_OFF equ 4

FILE_EXIST proc far
    mov bx, sp
    push word ptr ss:[bx+FILENAME_OFF+2]
    push word ptr ss:[bx+FILENAME_OFF]
    call DOS_ROPEN
    jc short not_there
    xchg bx, ax
    mov ah, 3Eh               ; close
    int 21h

not_there:
    sbb ax, ax
    inc ax
    retf 4
FILE_EXIST endp

even
_TEXT ends
end
