// master.lib's beeper driver as TH04 links it (bgm_init_finish, bgm_read_sdata,
// bgm_sound, bgm_effect_sound, bgm_stop_sound, bgm_stop_play, bgm_bell_org,
// bgm_set_tempo and the timer hook's effect path). PMD plays the music; the
// MML player is never started, so only its state flags are kept. Allocation
// sizes and order, port writes and the EFS parsing quirks follow the original,
// as the CPU comparison in check_th04_library.py verifies.
#pragma option -zCSHARED -3

#include <dos.h>

#include "src/shared/runtime/api.hpp"
#include "src/shared/memory/hmem.hpp"

extern "C" unsigned bgm_timer_divisor;	// master.lib's glb.tval
extern "C" void TH04_PASCAL bgm_timer_start(void);
extern "C" void TH04_PASCAL bgm_timer_stop(void);

enum {
	PMAX = 3,
	SMAX = 16,
	SBUFMAX = 256,
	BUFMAX = 4096,
	DEFTEMPO = 120,
	TVAL8ORG = 1997,
	TVAL10ORG = 2458,
	TCNTMAX = 20,
	FINISH = 1,

	BEEP_SW = 0x37,
	BEEP_ON = 0x06,
	BEEP_OFF = 0x07,
	BEEP_CNT = 0x3FDB,
	BEEP_MODE = 0x3FDF,

	// NoError, FileNotFound, InsufficientMemory and InvalidData come from
	// api.hpp.
	InvalidFormat = -11,
	GeneralFailure = -31,
};

static unsigned part_mbuf[PMAX];
static unsigned esound_sbuf[SMAX];
static unsigned far *esound_sptr[SMAX + 1];
static int glb_init;
static int glb_rflg;
static int glb_tcnt;
static unsigned glb_bufsiz;
static int glb_effect;
static unsigned glb_snum;
static unsigned glb_scnt;
static int glb_music;
static int glb_sound;
static unsigned glb_tp;
static unsigned long glb_clockbase;

static int clock_8mhz(void)
{
	return (*(unsigned char far *)MK_FP(0, 0x501) & 0x80);
}

static void bgm_bell_org(void)
{
	const unsigned count = (clock_8mhz() ? (TVAL8ORG / 2) : (TVAL10ORG / 2));
	outportb(BEEP_CNT, count);
	outportb(BEEP_CNT, (count >> 8));
	outportb(BEEP_SW, BEEP_OFF);
}

static int bgm_set_tempo(unsigned tempo)
{
	glb_tp = tempo;
	bgm_timer_divisor = (unsigned)(glb_clockbase / tempo);
	return NoError;
}

static int bgm_stop_play(void)
{
	if(glb_rflg != 1) {
		return GeneralFailure;
	}
	glb_rflg = 0;
	bgm_bell_org();
	return NoError;
}

static int bgm_stop_sound(void)
{
	if(glb_effect != 1) {
		return GeneralFailure;
	}
	glb_effect = 0;
	bgm_bell_org();
	return NoError;
}

extern "C" int TH04_PASCAL bgm_init(int bufsiz)
{
	unsigned i;
	if(glb_init) {
		return NoError;
	}
	const unsigned size = ((bufsiz > 0) ? bufsiz : BUFMAX);
	glb_bufsiz = size;
	for(i = 0; i < PMAX; i++) {
		part_mbuf[i] = (unsigned)hmem_allocbyte(size);
		if(!part_mbuf[i]) {
			return InsufficientMemory;
		}
	}
	for(i = 0; i < SMAX; i++) {
		esound_sbuf[i] = (unsigned)hmem_allocbyte((SBUFMAX * 2) + 1);
		if(!esound_sbuf[i]) {
			// master.lib frees this same, failed, slot.
			hmem_free((void __seg *)esound_sbuf[i]);
			return InsufficientMemory;
		}
	}
	glb_rflg = 0;
	glb_tcnt = 0;
	glb_effect = 0;
	glb_snum = 0;
	glb_scnt = 0;
	glb_music = 1;
	glb_sound = 1;
	glb_clockbase = (unsigned long)((clock_8mhz() ? TVAL8ORG : TVAL10ORG) & ~1) * DEFTEMPO;
	bgm_set_tempo(DEFTEMPO);
	for(i = 0; i < PMAX; i++) {
		unsigned char far *p = (unsigned char far *)MK_FP(part_mbuf[i], 0);
		for(unsigned j = 0; j < glb_bufsiz; j++) {
			p[j] = 0;
		}
	}
	bgm_timer_start();

	// Counter 2 of the beeper PIT: square wave, low then high byte.
	const unsigned count = (clock_8mhz() ? (TVAL8ORG / 2) : (TVAL10ORG / 2));
	outportb(BEEP_MODE, ((3 << 1) | 0x70));
	outportb(BEEP_CNT, count);
	outportb(BEEP_CNT, (count >> 8));
	glb_init = 1;
	return NoError;
}

extern "C" void TH04_PASCAL bgm_finish(void)
{
	unsigned i;
	if(glb_init) {
		bgm_stop_play();
		bgm_stop_sound();
		bgm_timer_stop();
		glb_init = 0;
	}
	for(i = 0; i < PMAX; i++) {
		if(part_mbuf[i]) {
			hmem_free((void __seg *)part_mbuf[i]);
			part_mbuf[i] = 0;
		}
	}
	for(i = 0; i < SMAX; i++) {
		if(esound_sbuf[i]) {
			hmem_free((void __seg *)esound_sbuf[i]);
			esound_sbuf[i] = 0;
		}
	}
}

// master.lib's DOS wrappers: a negative DOS error code on failure.
static int sdata_ropen(const char far *fn)
{
	int handle;
	return (_dos_open(fn, 0, &handle) ? FileNotFound : handle);
}

static long sdata_seek(int handle, long offset, int whence)
{
	const unsigned offset_low = (unsigned)offset;
	const unsigned offset_high = (unsigned)(offset >> 16);
	_DX = offset_low;
	_CX = offset_high;
	_BX = handle;
	_AX = (0x4200 | (whence & 0xFF));
	geninterrupt(0x21);
	const unsigned ax = _AX;
	const unsigned dx = _DX;
	if(_FLAGS & 1) {
		return -(long)(int)ax;
	}
	return (((long)dx << 16) | ax);
}

static int sdata_read(int handle, void far *buf, unsigned size)
{
	unsigned got;
	const unsigned error = _dos_read(handle, buf, size, &got);
	return (error ? -(int)error : (int)got);
}

// Decimal numbers separated by anything else. 0 ends a sound, as does the
// 256th sample. FFh ends the file; a number directly before it, or a sound
// without its 0, is dropped. A ';' starts a comment up to LF, unless it ends
// a number.
extern "C" int TH04_PASCAL bgm_read_sdata(const char far *fn)
{
	const int handle = sdata_ropen(fn);
	if(handle == FileNotFound) {
		return FileNotFound;
	}
	const unsigned size = (unsigned)sdata_seek(handle, 0, 2);
	sdata_seek(handle, 0, 0);
	const unsigned long wget = th04_smem_wget_core(size);
	if(wget >> 16) {
		return InsufficientMemory;
	}
	const unsigned buf_seg = (unsigned)wget;
	unsigned char far *buf = (unsigned char far *)MK_FP(buf_seg, 0);
	buf[(unsigned)sdata_read(handle, buf, size)] = 0xFF;
	_dos_close(handle);

	const unsigned senum = glb_snum;
	esound_sptr[glb_snum] = (unsigned far *)MK_FP(esound_sbuf[glb_snum], 0);
	unsigned samples = 0;
	unsigned si = 0;
	unsigned char al;
	for(;;) {
		for(;;) {
			al = buf[si++];
			if(al == ';') {
				do {
					al = buf[si++];
				} while((al != 0xFF) && (al != '\n'));
				if(al == 0xFF) {
					break;
				}
			}
			if(((al >= '0') && (al <= '9')) || (al == 0xFF)) {
				break;
			}
		}
		unsigned value = 0;
		while((al >= '0') && (al <= '9')) {
			value = ((value * 10) + (al - '0'));
			al = buf[si++];
		}
		if(al == 0xFF) {
			break;
		}
		*(esound_sptr[glb_snum]++) = value;
		if(value && (++samples != SBUFMAX)) {
			continue;
		}
		*esound_sptr[glb_snum] = 0;
		samples = 0;
		if(++glb_snum == SMAX) {
			break;
		}
		esound_sptr[glb_snum] = (unsigned far *)MK_FP(esound_sbuf[glb_snum], 0);
	}
	smem_release((void __seg *)buf_seg);
	return ((glb_snum == senum) ? InvalidFormat : NoError);
}

extern "C" int TH04_PASCAL bgm_sound(int num)
{
	if((num < 1) || (num > (int)glb_snum)) {
		return InvalidData;
	}
	if(glb_sound == 1) {
		bgm_bell_org();
		glb_scnt = num;
		esound_sptr[num - 1] = (unsigned far *)MK_FP(esound_sbuf[num - 1], 0);
		glb_effect = 1;
	}
	return NoError;
}

static int bgm_effect_sound(void)
{
	const unsigned i = (glb_scnt - 1);
	const unsigned hz = *esound_sptr[i];
	if(!hz) {
		esound_sptr[i] = (unsigned far *)MK_FP(esound_sbuf[i], 0);
		return FINISH;
	}
	esound_sptr[i]++;
	outportb(BEEP_SW, BEEP_ON);
	const unsigned long clock = (clock_8mhz() ? 0x1E7800ul : 0x258000ul);
	const unsigned count = ((hz <= (unsigned)(clock >> 16)) ? 0xFFFF : (unsigned)(clock / hz));
	outportb(BEEP_CNT, count);
	outportb(BEEP_CNT, (count >> 8));
	return 0;
}

// The effect half of master.lib's timer hook; bgm_timer.asm reloads the
// timer, calls this, and acknowledges the interrupt.
extern "C" unsigned TH04_PASCAL bgm_tick(void)
{
	if(++glb_tcnt == TCNTMAX) {
		glb_tcnt = 0;
		return 0;	// The MML player would run here; it is never started.
	}
	if((glb_tcnt & 3) || (glb_effect != 1)) {
		return 0;
	}
	if(bgm_effect_sound() == FINISH) {
		glb_effect = 0;
		if(glb_rflg == 0) {
			bgm_bell_org();
		}
	}
	return 0;
}
