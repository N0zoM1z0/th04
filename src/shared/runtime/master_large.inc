; Large-model assembly ABI used by migrated PC-98 graphics providers.
; Derived from ReC98 master.lib's func.inc; only the TH04 large-model path.
.386
.model use16 large SHARED
locals
RETSIZE equ 2
DATASIZE equ 2
LDATA = @DataSize
JMOV macro reg,lab
    mov reg,1234h
    org $-2
lab dw ?
endm
_push macro reg
    push reg
endm
_pop macro reg
    pop reg
endm
_lds macro reg,mem
    lds reg,mem
endm
_les macro reg,mem
    les reg,mem
endm
; master.lib's call of a far routine known to be in the same code segment:
; PUSH CS and a near call. Declare the target near.
_call macro dest
    push cs
    call near ptr dest
endm

; master.lib's function brackets (func.inc). FUNC aligns and publishes a far
; procedure; RETFUNC opens one without PUBLIC, aligned after its label.
func macro name
    public name
    even
name proc
    endfunc macro
        even
name endp
    endm
endm
retfunc macro name
name proc
    even
    endfunc macro
        even
name endp
    endm
endm

; Far data (DATASIZE 2): the small-model-only forms expand to nothing.
_mov macro a,b
    mov a,b
endm
_inc macro a
    inc a
endm
_add macro a,b
    add a,b
endm
s_inc macro a
endm
s_mov macro a,b
endm
s_push macro a
endm
s_pop macro a
endm
s_ macro a
endm
l_ macro a
    a
endm

; if(++reg == bufsize) reg = 0; destroys wreg.
RING_INC macro reg,bufsize,wreg
    inc reg
    cmp reg,bufsize
    sbb wreg,wreg
    and reg,wreg
endm
; dest = min(dest, cmpreg), unsigned; destroys wreg.
min2 macro dest,cmpreg,wreg
    sub dest,cmpreg
    sbb wreg,wreg
    and dest,wreg
    add dest,cmpreg
endm

; master.lib's error codes: negated DOS error numbers.
NoError            = 0
InvalidFunction    = -1
FileNotFound       = -2
PathNotFound       = -3
TooManyOpenFiles   = -4
AccessDenied       = -5
InvalidHandle      = -6
InsufficientMemory = -8
InvalidFormat      = -11
InvalidData        = -13
GeneralFailure     = -31
