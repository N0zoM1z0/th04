; master.lib's beeper music and sound-effect driver: constants and structures
; (bgm.inc).

BGM_STAT_PLAY	equ	1	; repeat code
BGM_STAT_MUTE	equ	0
BGM_STAT_REPT	equ	1
BGM_STAT_1TIM	equ	0
BGM_STAT_ON	equ	1
BGM_STAT_OFF	equ	0
BGM_MES_ON	equ	1	; parameters
BGM_MES_OFF	equ	0
BGM_MUSIC	equ	1
BGM_SOUND_	equ	2	; renamed from BGM_SOUND
BGM_COMPLETE	equ	NoError	; error numbers
BGM_FILE_ERR	equ	FileNotFound
BGM_FORMAT_ERR	equ	InvalidFormat
BGM_OVERFLOW	equ	InsufficientMemory
BGM_TOOMANY	equ	InvalidData
BGM_NO_MUSIC	equ	InvalidData
BGM_NOT_PLAY	equ	GeneralFailure
BGM_NOT_STOP	equ	GeneralFailure
BGM_EXTENT_ERR	equ	InvalidData

ON		equ	1
OFF		equ	0
TRUE		equ	1
FALSE		equ	0
FINISH		equ	1
NOTFIN		equ	0
SEND		equ	0
VEND		equ	0
BEEP_SW		equ	37h	; port addresses and values
BEEP_ON		equ	06h
BEEP_OFF	equ	07h
BEEP_CNT	equ	3fdbh
BEEP_MODE	equ	3fdfh
BEEP_CNT_AT	equ	42h
BEEP_MODE_AT	equ	43h
INTCTRL		equ	00h
EOI		equ	20h
IMR		equ	02h
TIMERMASK	equ	01h
TIMER_CNT	equ	71h
TIMER_SET	equ	77h
CLOCK_CHK	equ	42h
PMAX		equ	3	; parts
ALL_PART	equ	7	; all parts finished
BUFMAX		equ	4096	; score buffer of one part
SBUFMAX		equ	256	; buffer of one sound effect
MINNOTE		equ	32	; shortest note
MINLCNT		equ	1	; smallest length count
DEFTEMPO	equ	120	; default tempo
TEMPOMAX	equ	240	; highest tempo
TEMPOMIN	equ	30	; lowest tempo
DEFOCT		equ	4	; default octave
DEFLEN		equ	4	; default note length
DEFLCNT		equ	8	; default length count
DIVNUM		equ	8	; notes per octave
REST		equ	'H'	; rest
UNDF		equ	100	; undefined note
MMAX		equ	16	; most songs
SMAX		equ	16	; most sound effects
TIMER		equ	1	; timer period, 1 ms
TVAL8ORG	equ	1997	; timer counts, 8 MHz (1 ms)
TVAL10ORG	equ	2458	; 10 MHz (1 ms)
TVALATORG_RTC	equ	16	; 8192 Hz * 2, AT compatible (1 ms)
TVALATORG	equ	1193	; 1193.18 kHz, AT compatible (1 ms)
TVAL8ORG2	equ	19968	; 8 MHz (10 ms)
TVAL10ORG2	equ	24576	; 10 MHz (10 ms)
TCNTMAX		equ	20	; interrupts per processing step

; Status
SBSTAT		struc
bmusic		dw	?	; music on/off
bsound		dw	?	; sound effects on/off
bplay		dw	?	; playing
beffect		dw	?	; sound effect playing
brepeat		dw	?	; repeating
bmnum		dw	?	; registered songs
brnum		dw	?	; selected song
btempo		dw	?	; current tempo
bsnum		dw	?	; registered sound effects
bfnum		dw	?	; selected sound effect
SBSTAT		ends

; Global data
SGLB		struc
simr		dw	?	; interrupt mask register (renamed from imr)
tval		dw	?	; timer count
tp		dw	?	; tempo
rflg		dw	?	; BGM on/off
pnum		dw	?	; parts
pcnt		dw	?	; part counter
fin		dw	?	; finished parts
repsw		dw	?	; repeat on/off (renamed from rep)
tcnt		dw	?	; processing counter (once every 4)
bufsiz		dw	?	; score buffer size
buflast		dw	?	; end of the score buffer
mnum		dw	?	; registered songs
mcnt		dw	?	; selected song
track		dw	MMAX dup(?)	; track number of each song
pmask		dw	?	; part mask (renamed from mask)
mtp		dw	MMAX dup(?)	; tempo of each song
effect		dw	?	; sound effects on/off
snum		dw	?	; registered sound effects
scnt		dw	?	; selected sound effect
music		dw	?	; music on/off
sound		dw	?	; sound effects on/off
init		dw	?	; initialized
clockbase	dd	?	; timer count at tempo 120
SGLB		ends

; Part
SPART struc
pptr		dd	?	; score pointer (renamed from ptr)
mbuf		dd	?	; score buffer
note		dw	?	; current note
oct		dw	?	; current octave
len		dw	?	; current length
dflen		dw	?	; default length
lcnt		dw	?	; length counter
msk		dw	?	; part mask on/off (renamed from mask)
tnt		dw	?	; tenuto on/off
SPART ends

; Sound effect
SESOUND struc
sptr		dd	?	; sound data pointer
sbuf		dd	?	; sound data buffer
SESOUND ends
