; Seek and tell helpers for the MASTER single-file state.
; FILE_SEEK takes a long offset and a word origin (Pascal, 6 bytes); it is
; far in MAIN, OP and MAINE and calls the far FILE_FLUSH through PUSH CS.
; FILE_TELL returns the logical position in DX:AX; master.lib keeps it in the
; same module, so every program that seeks links it.

.8086

extrn FILE_FLUSH:near

_DATA segment word public 'DATA' use16
extrn file_BufPtr:word
extrn file_BufferPos:dword
extrn file_Eof:word
_DATA ends
DGROUP group _DATA

_TEXT segment word public 'CODE' use16
assume cs:_TEXT, ds:DGROUP

public FILE_SEEK, FILE_TELL

ifdef TH04_LARGE_PRODUCT
SEEK_DIR    equ 6
SEEK_POS_LO equ 8
SEEK_POS_HI equ 10
FILE_SEEK proc far
else
SEEK_DIR    equ 4
SEEK_POS_LO equ 6
SEEK_POS_HI equ 8
FILE_SEEK proc near
endif
ifdef TH04_LARGE_PRODUCT
    push cs
endif
    call FILE_FLUSH
    cmp bx, -1
    je short seek_error

    push bp
    mov bp, sp

    mov al, [bp+SEEK_DIR]
    mov ah, 42h
    mov dx, [bp+SEEK_POS_LO]
    mov cx, [bp+SEEK_POS_HI]
    int 21h
    pop bp

    mov ax, 4201h
    mov dx, 0
    mov cx, dx
    int 21h
    mov file_Eof, 0
    mov word ptr file_BufferPos, ax
    mov word ptr file_BufferPos+2, dx

seek_error:
ifdef TH04_LARGE_PRODUCT
    retf 6
else
    ret 6
endif
FILE_SEEK endp

even

ifdef TH04_LARGE_PRODUCT
FILE_TELL proc far
else
FILE_TELL proc near
endif
    mov ax, file_BufPtr
    xor dx, dx
    add ax, word ptr file_BufferPos
    adc dx, word ptr file_BufferPos+2
ifdef TH04_LARGE_PRODUCT
    retf
else
    ret
endif
FILE_TELL endp

_TEXT ends
end
