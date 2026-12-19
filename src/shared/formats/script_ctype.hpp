#ifndef TH04_SHARED_FORMATS_SCRIPT_CTYPE_HPP
#define TH04_SHARED_FORMATS_SCRIPT_CTYPE_HPP

// The dialog and cutscene script readers classify characters with <ctype.h>.
// With TC4J, byte-sized class masks make isdigit() and iscntrl() test the
// table byte in memory (TEST byte ptr), as the original code does; the
// header's int masks load and widen the byte first.
#include <ctype.h>

#if defined(__TURBOC__) && defined(__MSDOS__)
#undef _IS_DIG
#undef _IS_CTL
static const unsigned char _IS_DIG = 2;
static const unsigned char _IS_CTL = 32;
#endif

#endif
