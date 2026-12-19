#pragma option -zCMOTION_3_TEXT -zPmain_03
#pragma option -k- -G

// The two seg3 scroll helpers, compiled from the same body as the exact
// replay (src/main/scroll_y.inl) with the original translation unit's
// options. The product keeps them in its MOTION_3_TEXT segment.
#include "x86real.h"
#include "src/main/math/subpixel.hpp"
#include "src/main/scroll/scroll.hpp"

#define roll(y) \
	/* Sneaky! That's how we can pretend this is an actual function that */ \
	/* returns a value. */ \
	y; \
	if(y >= RES_Y) { \
		y -= RES_Y; \
	} else if(y < 0) { \
		y += RES_Y; \
	}

#include "src/main/scroll_y.inl"
