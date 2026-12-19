; PC-98 text-mode queries and ESC [> commands, as master.lib's large-model
; txesc module. All entries are far and take no arguments. The commands load
; their two characters into DH:DL and share one output tail.

.8086

_TEXT segment word public 'CODE' use16
assume cs:_TEXT

public TEXT_HEIGHT, TEXT_SYSTEMLINE_SHOWN
public TEXT_25LINE, TEXT_20LINE
public TEXT_CURSOR_HIDE, TEXT_CURSOR_SHOW
public TEXT_SYSTEMLINE_HIDE, TEXT_SYSTEMLINE_SHOW

; Text rows; one fewer while the function-key line is shown.
TEXT_HEIGHT proc far
    xor ax, ax
    mov es, ax
    mov al, es:[0712h]
    inc ax
    retf
TEXT_HEIGHT endp

even

; Whether the function-key line is shown.
TEXT_SYSTEMLINE_SHOWN proc far
    xor ax, ax
    mov es, ax
    mov al, es:[0711h]
    retf
TEXT_SYSTEMLINE_SHOWN endp

even

TEXT_25LINE proc far
    mov dx, '3l'
    jmp short put_command
TEXT_25LINE endp

even

TEXT_20LINE proc far
    mov dx, '3h'
    jmp short put_command
TEXT_20LINE endp

even

TEXT_CURSOR_HIDE proc far
    mov dx, '5h'
    jmp short put_command
TEXT_CURSOR_HIDE endp

even

TEXT_CURSOR_SHOW proc far
    mov dx, '5l'
    jmp short put_command
TEXT_CURSOR_SHOW endp

even

TEXT_SYSTEMLINE_HIDE proc far
    mov dx, '1h'
    jmp short put_command
TEXT_SYSTEMLINE_HIDE endp

even

TEXT_SYSTEMLINE_SHOW proc far
    mov dx, '1l'
    jmp short put_command
TEXT_SYSTEMLINE_SHOW endp

even

; ESC [ > DH DL
put_command proc far
    mov al, 27
    int 29h
    mov al, '['
    int 29h
    mov al, '>'
    int 29h
    mov al, dh
    int 29h
    mov al, dl
    int 29h
    retf
put_command endp
    db 0                      ; word alignment, as in master.lib

_TEXT ends
end
