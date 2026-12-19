; Private stand-in for OP.EXE in the position-independence route capture.
; First run: seed the resident with a fixed game and start MAIN.EXE or, if
; END_SEQUENCE is defined, a finished game and start MAINE.EXE directly.
; Second run, after the game returns to its menu: exit, so that GAME.BAT goes
; on to remove the sound driver and the ZUN.COM residents.
; With any argument: signal the observer that GAME.BAT has finished.
; The capture script supplies RANK, STAGE, PLAYCHAR, SHOTTYPE, SEED and
; optionally END_SEQUENCE. The MZ header is needed because execl() only overlays MZ files.
bits 16
cpu 386
org 100h - 20h                  ; CS = DS = PSP and the code starts at 0100h
MARKER equ 0F0h                 ; inside resident_t::unused_5
STACK_BYTES equ 100h
FILE_BYTES equ program_end - $$
 dw 'MZ', FILE_BYTES % 512, (FILE_BYTES + 511) / 512
 dw 0, 2, STACK_BYTES / 16, STACK_BYTES / 16
 dw -10h, program_end + STACK_BYTES, 0, start, -10h, 1Ch, 0
 times 20h - ($ - $$) db 0
start:
 push cs
 pop ds
 cmp byte [80h], 0
 jne done
 call load_resident
 cmp byte [es:MARKER], 0A5h
 je second_run
 mov byte [es:MARKER], 0A5h
 mov byte [es:00ch], 3          ; credit_lives
 mov byte [es:00eh], 3          ; credit_bombs
 mov byte [es:00fh], RANK
 mov byte [es:011h], STAGE
 mov byte [es:012h], '0' + PLAYCHAR
 mov byte [es:013h], '0' + STAGE
 mov dword [es:014h], SEED
 mov byte [es:019h], SHOTTYPE
 mov byte [es:01ah], 0          ; debug
 mov byte [es:03eh], 0          ; demo_num
 mov byte [es:048h], 1          ; zunsoft_shown
 mov byte [es:049h], 1          ; turbo_mode
%ifdef END_SEQUENCE
 mov byte [es:030h], END_SEQUENCE
 mov byte [es:025h], '0'        ; end_type_ascii
 mov dword [es:01dh], 05060708h ; score_last
 mov dword [es:021h], 01020304h
 mov word [es:026h], 44000      ; std_frames
 mov word [es:028h], 100        ; items_spawned
 mov word [es:02ah], 80         ; items_collected
 mov word [es:034h], 100        ; enemies_gone
 mov word [es:036h], 80         ; enemies_killed
 mov dword [es:044h], 44000     ; frames
%endif
 mov al, 1                      ; 16-color mode, which OP's graph_start() leaves on
 out 6ah, al
 mov ax, cs
 mov es, ax
 mov bx, (program_end - start + 100h + STACK_BYTES + 15) / 16
 mov ah, 4ah
 int 21h
 jc fail
 mov ax, cs
 mov [exec_block + 4], ax
 mov [exec_block + 8], ax
 mov [exec_block + 12], ax
 mov bx, exec_block
 mov dx, program_name
 mov ax, 4b00h
 int 21h
 push cs
 pop ds
 jc fail
 call load_resident
 cmp byte [es:MARKER], 5Ah
 jne fail
 jmp short leave_to_dos
second_run:
 mov byte [es:MARKER], 5Ah
leave_to_dos:
 mov ax, 4c00h
 int 21h
fail:
 mov eax, 4641494Ch             ; 'FAIL'
 jmp short signal
done:
 mov eax, 444F4E45h             ; 'DONE'
signal:
 mov ebx, 54483034h             ; 'TH04'
spin:
 jmp short spin
load_resident:
 mov dx, filename
 mov ax, 3d00h
 int 21h
 jc fail
 mov bx, ax
 mov dx, cfg
 mov cx, 10
 mov ah, 3fh
 int 21h
 mov ah, 3eh
 int 21h
 mov ax, [cfg+6]
 or ax, ax
 jz fail
 mov es, ax
 cmp byte [es:0], 'H'
 jne fail
 ret
filename db 'MIKO.CFG',0
cfg times 10 db 0
%ifdef END_SEQUENCE
program_name db 'MAINE.EXE',0
%else
program_name db 'MAIN.EXE',0
%endif
empty_tail db 0,13
exec_block dw 0, empty_tail, 0, 05ch, 0, 06ch, 0
program_end:
