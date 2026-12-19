; Invoke one MS-DOS function with AX and a DS:DX string pointer.
; Pascal ABI: string pointer followed by AX value; the callee removes them.
; ZUN.COM uses the near model (near string, RET 4). MAIN, OP and MAINE use
; master.lib's far version (far string, RETF 6).
; Returns absolute AX on error with DX=-1, or AX with DX=0 on success.

.8086

_DATA segment word public 'DATA' use16
_DATA ends
DGROUP group _DATA

_TEXT segment word public 'CODE' use16
assume cs:_TEXT, ds:DGROUP

public DOS_AXDX

ifdef TH04_LARGE_PRODUCT
STRING_OFF equ 6
AX_VALUE   equ 10

DOS_AXDX proc far
    push bp
    mov bp, sp
    push ds
    lds dx, dword ptr [bp+STRING_OFF]
    mov ax, [bp+AX_VALUE]
    int 21h
    pop ds
    sbb dx, dx
    xor ax, dx
    sub ax, dx
    pop bp
    retf 6
DOS_AXDX endp
else
STRING_OFF equ 4
AX_VALUE   equ 6

DOS_AXDX proc near
    push bp
    mov bp, sp
    mov dx, [bp+STRING_OFF]
    mov ax, [bp+AX_VALUE]
    int 21h
    sbb dx, dx
    xor ax, dx
    sub ax, dx
    pop bp
    ret 4
DOS_AXDX endp
endif

even
_TEXT ends
end
