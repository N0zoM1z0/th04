; VSync state of master.lib's vs[data], vs[bss] and vsync[bss].
; vsync_OldMask is nonzero while VSYNC_START's handlers are installed; it
; holds the saved IRQ 2 mask bit, with every other bit set.

.8086

_TEXT segment word public 'CODE' use16
_TEXT ends

_DATA segment word public 'DATA' use16
public _vsync_Proc, vsync_Proc
vsync_Proc label dword
_vsync_Proc dd 0              ; far callback run on each counted VSync

public _vsync_Delay, vsync_Delay
vsync_Delay label word
_vsync_Delay dw 0             ; 13311 at 31 kHz, which skips some interrupts

public vsync_OldMask, _vsync_OldMask
_vsync_OldMask label byte
vsync_OldMask db 0
even
_DATA ends

_BSS segment word public 'BSS' use16
public _vsync_Count1, vsync_Count1
vsync_Count1 label word
_vsync_Count1 dw ?
public _vsync_Count2, vsync_Count2
vsync_Count2 label word
_vsync_Count2 dw ?

public vsync_OldVect, _vsync_OldVect
_vsync_OldVect label dword
vsync_OldVect dd ?            ; previous INT 0Ah

public vsync_delay_count
vsync_delay_count dw ?
_BSS ends

DGROUP group _DATA, _BSS
end
