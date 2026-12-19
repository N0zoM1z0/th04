; PC-98 VSync interrupt counter, as master.lib's large-model vsync module.
; VSYNC_START installs VSYNC_COUNT on INT 0Ah and a CRT BIOS (INT 18h) hook
; that re-arms VSync after each BIOS call; VSYNC_END (alias VSYNC_LEAVE)
; restores both vectors and the IRQ mask. Both entries are far, without
; arguments. At 31 kHz, vsync_Delay makes the counter skip some interrupts.
;
; The handler offsets and the saved CRT BIOS vector are relative to this
; segment, which must not be part of a group.

.8086

VSYNC_VECT    equ 0Ah
CRTBIOS_VECT  equ 18h
VSYNC_IMR     equ 2           ; master PIC interrupt mask register
VSYNC_DISABLE equ 4

extrn GRAPH_EXTMODE:near, DOS_SETVECT:far

_DATA segment word public 'DATA' use16
extrn vsync_Proc:dword, vsync_Delay:word, vsync_OldMask:byte
extrn vsync_Count1:word, vsync_Count2:word, vsync_OldVect:dword
extrn vsync_delay_count:word
_DATA ends
DGROUP group _DATA

_TEXT segment word public 'CODE' use16
assume cs:_TEXT, ds:DGROUP

public VSYNC_START, VSYNC_END, VSYNC_LEAVE

raw_crtbios     dw ?          ; previous INT 18h (CRT BIOS)
raw_crtbios_seg dw ?

VSYNC_START proc far
    xor ax, ax                ; read the extended graphics mode
    push ax
    push ax
    push cs                   ; master.lib's _call
    call GRAPH_EXTMODE
    and ax, 0Ch
    cmp ax, 0Ch
    mov vsync_Delay, 13311
    je short now_31khz
    mov vsync_Delay, 0        ; 24 kHz
now_31khz:
    xor ax, ax
    mov vsync_Count1, ax
    mov vsync_Count2, ax
    cmp vsync_OldMask, al     ; already started?
    jne short start_ignore

    mov al, VSYNC_VECT
    push ax
    push cs
    mov ax, offset VSYNC_COUNT
    push ax
    call DOS_SETVECT
    mov word ptr vsync_OldVect, ax
    mov word ptr vsync_OldVect+2, dx

    pushf
    cli
    in al, VSYNC_IMR          ; save the IRQ 2 mask and enable VSync
    mov ah, al
    and al, not VSYNC_DISABLE
    out VSYNC_IMR, al
    popf
    or ah, not VSYNC_DISABLE
    mov vsync_OldMask, ah

    mov ax, CRTBIOS_VECT
    push ax
    push cs
    mov ax, offset CRTBIOS_COOK
    push ax
    call DOS_SETVECT
    mov cs:raw_crtbios, ax
    mov cs:raw_crtbios_seg, dx
    out 64h, al               ; arm the VSync interrupt
start_ignore:
    retf
VSYNC_START endp

CRTBIOS_COOK proc far
    pushf
    call dword ptr cs:raw_crtbios
    out 64h, al               ; re-arm VSync after the BIOS call
    iret
CRTBIOS_COOK endp

even

VSYNC_COUNT proc far
    push ax
    push ds
    mov ax, seg DGROUP
    mov ds, ax
    mov ax, vsync_Delay
    add vsync_delay_count, ax
    jc short count_end
    inc vsync_Count1
    inc vsync_Count2
    cmp word ptr vsync_Proc+2, 0
    je short count_end
    push bx
    push cx
    push dx
    push si                   ; for Pascal callbacks
    push di
    push es
    cld
    call dword ptr vsync_Proc
    pop es
    pop di
    pop si
    pop dx
    pop cx
    pop bx
    cli
count_end:
    pop ds
    mov al, 20h               ; EOI to the master PIC
    out 0, al
    out 64h, al               ; arm the next VSync interrupt
    pop ax
    iret
VSYNC_COUNT endp

VSYNC_END proc far
VSYNC_LEAVE label far
    cmp vsync_OldMask, 0      ; not started?
    je short end_ignore

    mov ax, CRTBIOS_VECT      ; restore the CRT BIOS vector
    push ax
    push cs:raw_crtbios_seg
    push cs:raw_crtbios
    call DOS_SETVECT

    pushf
    cli
    in al, VSYNC_IMR          ; disable VSync
    or al, 4
    out VSYNC_IMR, al
    popf

    mov ax, VSYNC_VECT        ; restore the VSync vector
    push ax
    push word ptr vsync_OldVect+2
    push word ptr vsync_OldVect
    call DOS_SETVECT

    pushf
    cli
    in al, VSYNC_IMR          ; restore the saved IRQ 2 mask
    and al, vsync_OldMask
    out VSYNC_IMR, al
    popf
    out 64h, al
    xor al, al
    mov vsync_OldMask, al
end_ignore:
    retf
VSYNC_END endp

even
_TEXT ends
end
