; Size of the MASTER single file, as master.lib's large-model file_size().
; Far, no arguments. Returns DX:AX from DOS_FILESIZE, or -1 on error.
; DOS is asked even when no file is open.

.8086

extrn DOS_FILESIZE:near

_DATA segment word public 'DATA' use16
extrn file_Handle:word
_DATA ends
DGROUP group _DATA

_TEXT segment word public 'CODE' use16
assume cs:_TEXT, ds:DGROUP

public FILE_SIZE

FILE_SIZE proc far
    push file_Handle
    push cs                   ; master.lib's _call of the far DOS_FILESIZE
    call DOS_FILESIZE
    jc short size_fault
    retf

size_fault:
    mov ax, dx                ; DX is already -1
    retf
FILE_SIZE endp

even
_TEXT ends
end
