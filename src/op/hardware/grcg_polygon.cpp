#include <dos.h>

#include "src/shared/hardware/graphics.hpp"

extern "C" int __cdecl ClipXL, ClipXW, ClipXR, ClipYT, ClipYH, ClipYB;
extern "C" unsigned __cdecl ClipYT_seg, ClipYB_adr;

// master.lib's grcg_polygon_c(): walks the left and right edges of a convex
// polygon from its top vertex and fills the trapezoids between vertex rows
// through the GRCG. The edge stepping (make_linework) and the clipped
// horizontal spans (draw_trapezoid) keep master.lib's 16-bit arithmetic, so
// the edge pixels are the original's.

struct linework_t {
	int x;
	unsigned dlx;	// added to s each row; its carry steps x by one more
	unsigned s;
	int d;	// floor of the slope
};

static linework_t trapez_a, trapez_b;

// VRAM words; the left byte is the low byte.
static const unsigned EDGES[17] = {
	0x0000, 0x0080, 0x00C0, 0x00E0, 0x00F0, 0x00F8, 0x00FC, 0x00FE, 0x00FF,
	0x80FF, 0xC0FF, 0xE0FF, 0xF0FF, 0xF8FF, 0xFCFF, 0xFEFF, 0xFFFF
};

static void make_linework(linework_t &w, int x1, int x2, int dy)
{
	w.x = x1;
	int dx = x2 - x1;
	unsigned divisor = (unsigned)dy;
	if(divisor == 0) {
		divisor = 1;
	}
	int quotient = dx / (int)divisor;
	int remainder = dx % (int)divisor;
	if(remainder < 0) {
		quotient--;
	}
	w.d = quotient;
	unsigned magnitude = (remainder < 0) ? (unsigned)-remainder : (unsigned)remainder;
	unsigned fraction = (unsigned)(((unsigned long)magnitude << 16) / divisor);
	w.dlx = (remainder < 0) ? (unsigned)-fraction : fraction;
	w.s = 0x8000u;
}

static void step(linework_t &w, int &x)
{
	const unsigned sum = w.s + w.dlx;
	const int carry = (sum < w.s);
	w.s = sum;
	x = x + w.d + carry;
}

static void draw_trapezoid(unsigned row_address, int rows_minus_1)
{
	unsigned far *vram = (unsigned far *)MK_FP(ClipYT_seg, 0);
	int ax_x = trapez_a.x;
	int bp_x = trapez_b.x;
	for(;;) {
		if(row_address <= ClipYB_adr) {
			int cx = ax_x - ClipXL;
			int bx = bp_x - ClipXL;
			if((cx & bx) >= 0) {
				if(cx <= bx) {
					const int t = cx;
					cx = bx;
					bx = t;
				}
				if(bx < 0) {
					bx = 0;
				}
				if((unsigned)cx >= (unsigned)ClipXW) {
					cx = ClipXW;
				}
				cx -= bx;
				if(cx >= 0) {
					bx += ClipXL;
					unsigned di = row_address + (((unsigned)bx >> 4) << 1);
					const unsigned left = (unsigned)bx & 15u;
					cx += (int)left;
					cx -= 16;
					unsigned word = ~EDGES[left];
					const unsigned right = (unsigned)cx & 15u;
					int middle = cx >> 4;
					if(middle >= 0) {
						vram[di >> 1] = word;
						di += 2;
						while(middle--) {
							vram[di >> 1] = 0xFFFFu;
							di += 2;
						}
						word = 0xFFFFu;
					}
					vram[di >> 1] = word & EDGES[right + 1];
				}
			}
		}
		step(trapez_a, ax_x);
		trapez_a.x = ax_x;
		step(trapez_b, bp_x);
		row_address += 80;
		if(--rows_minus_1 < 0) {
			break;
		}
	}
	trapez_b.x = bp_x;
}

static unsigned row_of(int y)
{
	return (unsigned)(y - ClipYT) * 80u;
}

extern "C" void TH04_PASCAL grcg_polygon_c(
	const screen_point_t far *pts, int npoint
)
{
	const int last = npoint - 1;
	int nl = 0, nr = 0;
	int ty = pts[0].y, by = pts[0].y;
	int lx = pts[0].x, rx = pts[0].x;
	for(int vertex = 1; vertex <= last; vertex++) {
		const int y = pts[vertex].y;
		if(y < ty) {
			nl = nr = vertex;
			ty = y;
		} else if(ty == y) {
			nr = vertex;
		} else if(by < y) {
			by = y;
		}
		const int x = pts[vertex].x;
		if(lx >= x) {
			lx = x;
		} else if(rx < x) {
			rx = x;
		}
	}
	if((ClipXR < lx) || (ClipXL > rx) || (ClipYB < ty) || (ClipYT > by)) {
		return;
	}
	if(ClipYB < by) {
		by = ClipYB;
	}
	if((nl == 0) && (nr == last)) {
		nl = last;
		nr = 0;
	}

	// Left edge: skip the part above the clip rectangle.
	int i, ly, ry;
	int index = nl;
	do {
		i = index;
		if(--index < 0) {
			index = last;
		}
	} while(pts[index].y < ClipYT);
	ly = pts[index].y;
	nl = index;
	int top = pts[i].y;
	int wx = pts[i].x;
	if(top < ClipYT) {
		wx += (int)(((long)(wx - pts[nl].x) * (long)(ClipYT - top)) / (long)(top - ly));
		top = ClipYT;
	}
	ty = top;
	make_linework(trapez_a, wx, pts[nl].x, ly - ty);

	// Right edge.
	index = nr;
	do {
		i = index;
		if(++index > last) {
			index = 0;
		}
	} while(pts[index].y < ClipYT);
	ry = pts[index].y;
	nr = index;
	wx = pts[i].x;
	if(pts[i].y < ty) {
		wx += (int)(((long)(ClipYT - pts[i].y) * (long)(wx - pts[nr].x)) / (long)(pts[i].y - ry));
	}
	make_linework(trapez_b, wx, pts[nr].x, ry - ty);

	int y = ty;
	for(;;) {
		const int y2 = (ly <= ry) ? ly : ry;
		if(by <= y2) {
			break;
		}
		draw_trapezoid(row_of(y), y2 - 1 - y);
		y = y2;
		if(y == ly) {
			const int x1 = pts[nl].x;
			if(--nl < 0) {
				nl = last;
			}
			ly = pts[nl].y;
			make_linework(trapez_a, x1, pts[nl].x, ly - y);
		}
		if(ry == y) {
			const int x1 = pts[nr].x;
			if(++nr > last) {
				nr = 0;
			}
			ry = pts[nr].y;
			make_linework(trapez_b, x1, pts[nr].x, ry - y);
		}
	}
	draw_trapezoid(row_of(y), by - y);
}
