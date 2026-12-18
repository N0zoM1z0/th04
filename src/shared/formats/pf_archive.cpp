// TH04's packed-file layer: master.lib's pfstart()/pfend() and INT 21h hook
// (pfint21.asm), ZUN's pfopen() for the PAR format (th03/formats/pfopen.asm),
// and the master.lib member readers and buffered files below them. The
// interrupt entry is in pf_int21.asm; it calls pf_dispatch() with the saved
// registers. Allocation sizes and order, the DOS calls and every quirk follow
// the original, as the CPU comparison in check_th04_library.py verifies.
#pragma option -zCSHARED -3

#include <dos.h>

#include "src/shared/runtime/api.hpp"

enum {
	EOF_ = -1,

	// pfHeader, one 32-byte directory record.
	PF_RECORD_BYTES = 32,
	PF_RECORD_AUX = 2,
	PF_RECORD_NAME = 3,
	PF_RECORD_PACKED_SIZE = 16,
	PF_RECORD_ORIGINAL_SIZE = 18,
	PF_RECORD_OFFSET = 20,
	PF_NONE = 0xF388,	// stored
	PF_LEN = 0x9595,	// run-length encoded

	PFILE_BYTES = 31,	// size PFILE
	BFILE_BYTES = 9,	// size BFILE, including the first buffer byte
	ARCHIVE_HEADER_BYTES = 16,

	PFENOTOPEN = 1,
	PFENOTFOUND = 2,
	PFENOMEM = 3,
	PFEUNKNOWN = 5,
};

enum pf_getc_t { PF_GETC_STORED, PF_GETC_LEN };
enum pf_getx_t { PF_GETX_PLAIN, PF_GETX_KEYED };

// master.lib's PFILE and BFILE, each in its own heap block.
struct PFILE {
	unsigned bf;	// BFILE segment
	unsigned getc;	// pf_getc_t
	unsigned getx;	// pf_getx_t
	unsigned long size;	// packed size
	unsigned long read;	// packed bytes read
	unsigned long home;	// offset of the member in the archive
	unsigned long loc;	// logical position
	unsigned long osize;	// original size
	int cnt;	// remaining copies of a run
	int ch;	// last byte, for runs
	unsigned char key;
};

struct BFILE {
	int hdl;
	unsigned left;
	unsigned pos;
	unsigned siz;
	unsigned char buff[1];
};

// Saved registers and interrupt frame, as pf_int21.asm pushes them.
struct PfFrame {
	unsigned es, ds, bp, di, si, dx, cx, bx, ax, ip, cs, flags;
};
typedef char PfFrameSize[(sizeof(PfFrame) == 24) ? 1 : -1];

extern "C" int TH04_PASCAL pf_hook_install(void);
extern "C" void TH04_PASCAL pf_hook_remove(void);
extern "C" unsigned bbufsiz;
extern "C" unsigned pferrno;

static char parfilename[128];
static unsigned pfint21_pf;	// PFILE segment of the intercepted member
static int pfint21_handle;	// its DOS handle, or -1
static unsigned pfint21_entries;	// decrypted directory
static int hooked;

#define pf_at(seg) ((PFILE far *)MK_FP(seg, 0))
#define bf_at(seg) ((BFILE far *)MK_FP(seg, 0))
#define pferrno_byte (*(unsigned char *)&pferrno)

// --- Buffered files ---------------------------------------------------------

static int bfill(BFILE far *bf)
{
	unsigned bytes_read;
	if(_dos_read(bf->hdl, bf->buff, bf->siz, &bytes_read) || !bytes_read) {
		bf->left = 0;
		return EOF_;
	}
	bf->left = (bytes_read - 1);
	bf->pos = 1;
	return bf->buff[0];
}

static int bgetc(unsigned bfseg)
{
	BFILE far *bf = bf_at(bfseg);
	if(bf->left == 0) {
		return bfill(bf);
	}
	bf->left--;
	return bf->buff[bf->pos++];
}

static void bseek_(unsigned bfseg, unsigned long offset, int whence)
{
	BFILE far *bf = bf_at(bfseg);
	const unsigned left = bf->left;
	bf->left = 0;
	if(whence == 1) {
		offset -= left;
	}
	const unsigned handle = bf->hdl;
	const unsigned offset_high = (unsigned)(offset >> 16);
	const unsigned offset_low = (unsigned)offset;
	_DX = offset_low;
	_CX = offset_high;
	_BX = handle;
	_AX = (0x4200 | (whence & 0xFF));
	geninterrupt(0x21);
}

static unsigned bopenr(const char far *fn)
{
	const unsigned bfseg = (unsigned)hmem_allocbyte(bbufsiz + BFILE_BYTES);
	int handle;
	if(!bfseg) {
		pferrno_byte = PFENOMEM;
		return 0;
	}
	if(_dos_open(fn, 0, &handle)) {
		hmem_free((void __seg *)bfseg);
		pferrno_byte = PFENOTOPEN;
		return 0;
	}
	BFILE far *bf = bf_at(bfseg);
	bf->hdl = handle;
	bf->left = 0;
	bf->siz = bbufsiz;
	return bfseg;
}

static void bcloser(unsigned bfseg)
{
	_dos_close(bf_at(bfseg)->hdl);
	hmem_free((void __seg *)bfseg);
}

// --- Members ------------------------------------------------------------------

static int pfgetx(PFILE far *pf)
{
	if(pf->read >= pf->size) {
		return EOF_;
	}
	pf->read++;
	pf->loc++;
	int c = bgetc(pf->bf);
	if((pf->getx == PF_GETX_KEYED) && (c >= 0)) {
		c ^= pf->key;
	}
	return c;
}

static int pfgetc(unsigned pfseg)
{
	PFILE far *pf = pf_at(pfseg);
	if(pf->getc == PF_GETC_STORED) {
		return pfgetx(pf);
	}
	// A byte equal to the previous one is followed by a count of further
	// copies. That count byte is not part of the logical position.
	if(pf->cnt) {
		pf->cnt--;
		pf->loc++;
		return pf->ch;
	}
	const int c = pfgetx(pf);
	if(c < 0) {
		return c;
	}
	const int repeated = (c == pf->ch);
	pf->ch = c;
	if(!repeated) {
		return c;
	}
	const int count = pfgetx(pf);
	if(count >= 0) {
		pf->cnt = count;
		pf->loc--;
	}
	return c;
}

static unsigned pfread(unsigned pfseg, unsigned char far *buf, unsigned size)
{
	unsigned done = 0;
	while(done < size) {
		const int c = pfgetc(pfseg);
		if(c < 0) {
			break;
		}
		buf[done++] = c;
	}
	return done;
}

// Reads forward; returns the logical position.
static unsigned long pfseek(unsigned pfseg, unsigned long count)
{
	while(count) {
		if(pfgetc(pfseg) < 0) {
			break;
		}
		count--;
	}
	return pf_at(pfseg)->loc;
}

static void pfrewind(unsigned pfseg)
{
	PFILE far *pf = pf_at(pfseg);
	pf->cnt = 0;
	pf->ch = EOF_;
	pf->read = 0;
	pf->loc = 0;
	bseek_(pf->bf, pf->home, 0);
}

static void pfclose(unsigned pfseg)
{
	bcloser(pf_at(pfseg)->bf);
	hmem_free((void __seg *)pfseg);
}

static unsigned char toupper_ascii(unsigned char c)
{
	return (((unsigned char)(c - 'a')) <= ('z' - 'a')) ? (c - ('a' - 'A')) : c;
}

static int str_ieq(const char far *s1, const char far *s2)
{
	for(;;) {
		const unsigned char a = toupper_ascii(*s1++);
		const unsigned char b = toupper_ascii(*s2++);
		if(a != b) {
			return 0;
		}
		if(!b) {
			return 1;
		}
	}
}

static unsigned pfopen(const char far *parfile, const char far *file)
{
	const unsigned pfseg = (unsigned)hmem_allocbyte(PFILE_BYTES);
	if(!pfseg) {
		pferrno_byte = PFENOMEM;
		return 0;
	}
	const unsigned bfseg = bopenr(parfile);
	if(!bfseg) {
		hmem_free((void __seg *)pfseg);
		return 0;
	}
	PFILE far *pf = pf_at(pfseg);
	pf->bf = bfseg;

	// The search stops at the terminal record, whose zero type then fails
	// below: a missing name is reported as an unknown type, after a seek.
	const unsigned char far *entry = (const unsigned char far *)MK_FP(pfint21_entries, 0);
	while(entry[0] && !str_ieq(file, (const char far *)(entry + PF_RECORD_NAME))) {
		entry += PF_RECORD_BYTES;
	}
	pf->home = *(const unsigned long far *)(entry + PF_RECORD_OFFSET);
	bseek_(bfseg, pf->home, 0);
	pf->getx = PF_GETX_PLAIN;
	if(entry[PF_RECORD_AUX]) {
		pf->key = entry[PF_RECORD_AUX];
		pf->getx = PF_GETX_KEYED;
	}
	const unsigned type = *(const unsigned far *)entry;
	if(type == PF_NONE) {
		pf->getc = PF_GETC_STORED;
	} else if(type == PF_LEN) {
		pf->getc = PF_GETC_LEN;
		pf->cnt = 0;
		pf->ch = EOF_;
	} else {
		pferrno = PFEUNKNOWN;
		bcloser(bfseg);
		hmem_free((void __seg *)pfseg);
		return 0;
	}
	pf->size = *(const unsigned far *)(entry + PF_RECORD_PACKED_SIZE);
	pf->osize = *(const unsigned far *)(entry + PF_RECORD_ORIGINAL_SIZE);
	pf->read = 0;
	pf->loc = 0;
	return pfseg;
}

// --- INT 21h ----------------------------------------------------------------

static int dos_ok(PfFrame far *frame, unsigned ax)
{
	frame->ax = ax;
	frame->flags &= ~1;
	return 1;
}

static int dos_error(PfFrame far *frame)
{
	frame->ax = 1;
	frame->flags |= 1;
	return 1;
}

// Returns 0 to pass the call on to DOS, 1 to return the edited frame.
// EXIT (4Ch) is handled in pf_int21.asm.
extern "C" int TH04_PASCAL pf_dispatch(PfFrame far *frame)
{
	const unsigned char function = (frame->ax >> 8);
	const unsigned char al = frame->ax;
	const int handle = pfint21_handle;

	// An if chain rather than a switch: TC4J would put a jump table of
	// near code offsets into this far-called module.
	if(function == 0x3D) {	// open: read-only, and only one member at a time
		if((al & 0x0F) || (handle >= 0)) {
			return 0;
		}
		const unsigned pfseg = pfopen(
			parfilename, (const char far *)MK_FP(frame->ds, frame->dx)
		);
		if(!pfseg) {
			return 0;
		}
		pfint21_pf = pfseg;
		pfint21_handle = bf_at(pf_at(pfseg)->bf)->hdl;
		return dos_ok(frame, pfint21_handle);
	}
	if(function == 0x3E) {	// close
		if(frame->bx != handle) {
			return 0;
		}
		pfclose(pfint21_pf);
		pfint21_pf = 0;
		pfint21_handle = -1;
		return dos_ok(frame, frame->ax);
	}
	if(function == 0x3F) {	// read
		if(frame->bx != handle) {
			return 0;
		}
		return dos_ok(frame, pfread(
			pfint21_pf, (unsigned char far *)MK_FP(frame->ds, frame->dx), frame->cx
		));
	}
	if(function == 0x42) {	// seek; from the end, the offset is ignored
		if(frame->bx != handle) {
			return 0;
		}
		if((int)frame->cx < 0) {
			return dos_error(frame);
		}
		unsigned long offset = (((unsigned long)frame->cx << 16) | frame->dx);
		if((signed char)al < 1) {
			pfrewind(pfint21_pf);
		} else if(al > 1) {
			const PFILE far *pf = pf_at(pfint21_pf);
			offset = (pf->osize - pf->loc);
		}
		const unsigned long location = pfseek(pfint21_pf, offset);
		frame->dx = (unsigned)(location >> 16);
		return dos_ok(frame, (unsigned)location);
	}
	if(function == 0x46) {	// force duplicate: master.lib's handle test always fails
		return dos_error(frame);
	}
	// Write, duplicate, file date and time, lock, and the IOCTL subfunctions
	// that take a handle fail on the member's handle.
	if((function == 0x40) || (function == 0x45) || (function == 0x57) || (function == 0x5C) ||
		((function == 0x44) && (0x14CFu & (((al & 31) < 16) ? (1u << (al & 31)) : 0)))) {
		if(frame->bx == handle) {
			return dos_error(frame);
		}
	}
	return 0;
}

// --- Start and end ------------------------------------------------------------

extern "C" void TH04_PASCAL pfend(void)
{
	if(!hooked) {
		return;
	}
	pf_hook_remove();
	hooked = 0;
	// master.lib frees the directory only when a member is still open.
	if(pfint21_pf) {
		pfclose(pfint21_pf);
		hmem_free((void __seg *)pfint21_entries);
	}
}

extern "C" void TH04_PASCAL pfstart(const unsigned char far *parfile)
{
	if(!hooked) {
		file_ropen((const char far *)parfile);
		const unsigned header_seg = (unsigned)hmem_allocbyte(ARCHIVE_HEADER_BYTES);
		file_read(MK_FP(header_seg, 0), ARCHIVE_HEADER_BYTES);
		const unsigned far *header = (const unsigned far *)MK_FP(header_seg, 0);
		const unsigned entries_size = header[0];
		unsigned char key = header[3];
		hmem_free((void __seg *)header_seg);

		pfint21_entries = (unsigned)hmem_allocbyte(entries_size);
		file_read(MK_FP(pfint21_entries, 0), entries_size);
		file_close();

		// Each byte's plain value is subtracted from the key; a size of 0
		// runs 65536 times, as LOOP does.
		unsigned char far *p = (unsigned char far *)MK_FP(pfint21_entries, 0);
		unsigned count = entries_size;
		do {
			*p ^= key;
			key -= *p;
			p++;
		} while(--count);

		pfint21_pf = 0;
		pfint21_handle = -1;
		pf_hook_install();
		hooked = 1;
	}
	unsigned i = 0;
	do {
		parfilename[i] = parfile[i];
	} while(parfile[i++]);
}
