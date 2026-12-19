#include "src/shared/hardware/graphics.hpp"

typedef uint16_t dots16_t;
typedef int16_t vram_offset_t;

extern vram_word_amount_t egcrect_w;
vram_word_amount_t egcrect_w;

#define DEFCONV pascal
#define FLAGS_SIGN (_FLAGS & 0x80)

// The original places this module in SHARED, with the copier before its
// setup helper and each function padded to an even address.
#pragma codeseg SHARED
static void near egc_start_copy(void);

#include "src/op/hardware/egc_copy_rect_1_to_0_16.inl"
#pragma codestring "\x90"
#include "src/op/hardware/egc_start_copy.inl"
#pragma codestring "\x90"
#pragma codeseg
