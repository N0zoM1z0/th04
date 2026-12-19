#include <dos.h>

#include "src/shared/hardware/graphics.hpp"

extern "C" int __cdecl ClipXL, ClipXR, ClipYT, ClipYH, ClipYB;
extern "C" unsigned __cdecl ClipYT_seg;

// master.lib's super_put_rect(): super_put() when the pattern lies inside
// the clip rectangle, nothing when it lies outside, and otherwise a clipped
// redraw through the GRCG in five passes (mask, then B, R, G and E). The
// clipped path keeps master.lib's byte arithmetic, including the source byte
// before a left-clipped row that its shift loop reads.

static unsigned char ptn_byte(unsigned segment, unsigned offset)
{
	return *(const unsigned char far *)MK_FP(segment, offset);
}

static void superptr_draw(
	unsigned segment, unsigned si, unsigned di, int rows, int drawlen,
	unsigned linebyte, unsigned char shift, unsigned char lmask,
	unsigned char rmask
)
{
	unsigned char far *vram = (unsigned char far *)MK_FP(ClipYT_seg, 0);
	if(shift == 0) {
		while(rows--) {
			vram[di++] = ptn_byte(segment, si++) & lmask;
			if(drawlen >= 1) {
				for(int i = 0; i < (drawlen - 1); i++) {
					vram[di++] = ptn_byte(segment, si++);
				}
				vram[di++] = ptn_byte(segment, si++) & rmask;
			}
			si += (linebyte - 1) - drawlen;
			di += (80 - 1) - drawlen;
		}
		return;
	}
	// The previous byte starts at zero only when the source offset is zero.
	unsigned char previous = 0;
	int first = 1;
	while(rows--) {
		if(!(first && (si == 0))) {
			previous = ptn_byte(segment, si - 1);
		}
		first = 0;
		unsigned char current = ptn_byte(segment, si++);
		unsigned pair = ((unsigned)previous << 8) | current;
		vram[di++] = (unsigned char)(pair >> shift) & lmask;
		if(drawlen >= 1) {
			for(int i = 0; i < (drawlen - 1); i++) {
				previous = current;
				current = ptn_byte(segment, si++);
				pair = ((unsigned)previous << 8) | current;
				vram[di++] = (unsigned char)(pair >> shift);
			}
			previous = current;
			current = ptn_byte(segment, si++);
			pair = ((unsigned)previous << 8) | current;
			vram[di++] = (unsigned char)(pair >> shift) & rmask;
		}
		si += (linebyte - 1) - drawlen;
		di += (80 - 1) - drawlen;
	}
}

extern "C" void TH04_PASCAL super_put_rect(int x, int y, int num)
{
	const unsigned segment = super_patdata[num];
	const unsigned size = super_patsize[num];
	const unsigned linebyte = (size >> 8);
	int ylen = (int)(size & 0xFF);
	int rx = (int)(x + (linebyte << 3) - 1);
	const unsigned planesize = linebyte * (unsigned)ylen;

	if((rx <= ClipXR) && (x >= ClipXL) && (ClipYT <= y) && ((ylen + y) < ClipYB)) {
		super_put(x, y, num);
		return;
	}
	if((rx < ClipXL) || (x > ClipXR) || (ClipYB < y) || ((ylen + y) <= ClipYT)) {
		return;
	}
	if(rx > ClipXR) {
		rx = ClipXR;
	}
	const unsigned char shift = (unsigned char)(x & 7);
	unsigned si = 0;
	if(x < ClipXL) {
		si += ((unsigned)ClipXL >> 3);
		si -= (unsigned)(x >> 3);
		x = ClipXL;
	}
	int top = y - ClipYT;
	if(top < 0) {
		ylen += top;
		si -= (unsigned)(top * (int)linebyte);
		top = 0;
	}
	const int over = (ylen + top - 1) - ClipYH;
	if(over > 0) {
		ylen -= over;
	}
	const unsigned byte_x = ((unsigned)x >> 3);
	const unsigned di = (unsigned)(top * 80) + byte_x;
	unsigned char rmask = (unsigned char)((signed char)0x80 >> (rx & 7));
	unsigned char lmask = (unsigned char)(0xFFu >> (x & 7));
	const int drawlen = (int)(((unsigned)rx >> 3) - byte_x);
	if(drawlen == 0) {
		lmask &= rmask;
	}

	outportb(0x7C, 0xC0);
	outportb(0x7E, 0x00);
	outportb(0x7E, 0x00);
	outportb(0x7E, 0x00);
	outportb(0x7E, 0x00);
	superptr_draw(segment, si, di, ylen, drawlen, linebyte, shift, lmask, rmask);
	si += planesize;

	outportb(0x7C, 0xCE);
	outportb(0x7E, 0xFF);
	outportb(0x7E, 0xFF);
	outportb(0x7E, 0xFF);
	outportb(0x7E, 0xFF);
	superptr_draw(segment, si, di, ylen, drawlen, linebyte, shift, lmask, rmask);
	si += planesize;
	outportb(0x7C, 0xCD);
	superptr_draw(segment, si, di, ylen, drawlen, linebyte, shift, lmask, rmask);
	si += planesize;
	outportb(0x7C, 0xCB);
	superptr_draw(segment, si, di, ylen, drawlen, linebyte, shift, lmask, rmask);
	si += planesize;
	outportb(0x7C, 0xC7);
	superptr_draw(segment, si, di, ylen, drawlen, linebyte, shift, lmask, rmask);

	outportb(0x7C, 0x00);
}
