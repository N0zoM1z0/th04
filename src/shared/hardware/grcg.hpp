#ifndef TH04_SHARED_HARDWARE_GRCG_HPP
#define TH04_SHARED_HARDWARE_GRCG_HPP

// ZUN's own GRCG mode macros. Code that uses them writes port 7Ch inline
// instead of calling master.lib's grcg_off(); the original OP, MAIN and
// MAINE do both, depending on the translation unit.
#include "src/shared/hardware/graphics.hpp"

#undef grcg_off
#define grcg_setmode(mode) \
	outportb(0x7C, mode)
#define grcg_off() \
	outportb(0x7C, 0)

#endif
