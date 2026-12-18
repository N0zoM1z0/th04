; OP's large-model DOS_PUTS2, as master.lib's far version: prints a far
; string through DOS function 02h, with CR before each LF.
; The shared near/Tiny implementation belongs to ZUN and must keep its ABI.

    .8086
    .model use16 large SHARED
    .code SHARED

public DOS_PUTS2

DOS_PUTS2 proc far
    mov bx, sp
    mov cx, si
    push ds
    lds si, dword ptr ss:[bx+4]
    lodsb
    or al, al
    jz short done
    mov ah, 2

next_character:
    cmp al, 0Ah
    jne short emit_character
    mov dl, 0Dh
    int 21h
    mov al, 0Ah

emit_character:
    mov dl, al
    int 21h
    lodsb
    or al, al
    jnz short next_character

done:
    pop ds
    mov si, cx
    retf 4
DOS_PUTS2 endp

end
