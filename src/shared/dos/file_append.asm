; Open or create the MASTER single file for append.
; Pascal ABI: one filename pointer, removed by the callee. ZUN.COM passes a
; near pointer; MAIN, OP and MAINE use master.lib's far version.

.8086

extrn DOS_AXDX:near

_DATA segment word public 'DATA' use16
extrn file_Handle:word
extrn file_InReadBuf:word
extrn file_BufPtr:word
extrn file_Eof:word
extrn file_ErrorStat:word
extrn file_BufferPos:dword
_DATA ends
DGROUP group _DATA

_TEXT segment word public 'CODE' use16
assume cs:_TEXT, ds:DGROUP

public FILE_APPEND

ifdef TH04_LARGE_PRODUCT
FILENAME_OFF equ 6
FILE_APPEND proc far
else
FILENAME_OFF equ 4
FILE_APPEND proc near
endif
    push bp
    mov bp, sp

    mov ax, 0
    mov bx, file_Handle
    cmp bx, -1
    jne short append_exit

    mov ax, 3D02h
    push ax
ifdef TH04_LARGE_PRODUCT
    ; master.lib's _call: the far DOS_AXDX through PUSH CS and a near call.
    push word ptr [bp+FILENAME_OFF+2]
    push word ptr [bp+FILENAME_OFF]
    push cs
else
    push word ptr [bp+FILENAME_OFF]
endif
    call DOS_AXDX
    or ax, dx
    mov file_Handle, ax
    mov cx, ax

    xor ax, ax
    mov file_InReadBuf, ax
    mov file_BufPtr, ax
    mov file_Eof, ax
    mov file_ErrorStat, ax
    mov word ptr file_BufferPos, ax
    mov word ptr file_BufferPos+2, ax

    inc dx
    jz short append_exit

    mov bx, cx
    xor cx, cx
    mov dx, cx
    mov ax, 4202h
    int 21h
    mov word ptr file_BufferPos, ax
    mov word ptr file_BufferPos+2, dx
    mov ax, 1

append_exit:
    pop bp
ifdef TH04_LARGE_PRODUCT
    retf 4
else
    ret 2
endif
FILE_APPEND endp

_TEXT ends
end
