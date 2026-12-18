// master.lib's resident palette, as linked into the original OP
// (respal_exist.asm, respal_free.asm). The palette lives in a 4-paragraph
// DOS block that belongs to no process (owner FFFFh) and starts with an ID,
// so a later program finds it again by walking the DOS memory chain.

#include <dos.h>

#include "src/shared/runtime/api.hpp"

static const char RESPAL_ID[] = "pal98 grb";
static unsigned respal_segment;

enum {
	RESPAL_ID_LEN = sizeof(RESPAL_ID),	// with the terminating NUL
	RESPAL_PARAGRAPHS = 4,	// 64 bytes: the 16-byte header and the palette
	DOS_STRATEGY_BEST_FIT = 1,
	DOS_STRATEGY_LAST_FIT = 2,
	MCB_OWNER_NONE = 0xFFFF
};

#define mcb_flag(mcb) (*(const char far *)MK_FP(mcb, 0))
#define mcb_owner(mcb) (*(unsigned far *)MK_FP(mcb, 1))
#define mcb_size(mcb) (*(const unsigned far *)MK_FP(mcb, 3))

static int respal_id_at(unsigned segment)
{
	const char far *p = (const char far *)MK_FP(segment, 0);
	for(int i = 0; i < RESPAL_ID_LEN; i++) {
		if(p[i] != RESPAL_ID[i]) {
			return 0;
		}
	}
	return 1;
}

static unsigned dos_strategy_get(void)
{
	_AX = 0x5800;
	geninterrupt(0x21);
	return _AX;
}

static void dos_strategy_set(unsigned strategy)
{
	_BX = strategy;
	_AX = 0x5801;
	geninterrupt(0x21);
}

// Returns the segment, or the DOS error code with [failed] set, as master.lib
// sees AX and the carry flag.
static unsigned dos_alloc(unsigned paragraphs, int &failed)
{
	_BX = paragraphs;
	_AH = 0x48;
	geninterrupt(0x21);
	const unsigned segment = _AX;
	failed = (_FLAGS & 1);
	return segment;
}

static void dos_free(unsigned segment)
{
	_ES = segment;
	_AH = 0x49;
	geninterrupt(0x21);
}

extern "C" int TH04_PASCAL respal_exist(void)
{
	_AH = 0x52;
	geninterrupt(0x21);
	const unsigned list_offset = _BX;
	const unsigned list_segment = _ES;
	unsigned mcb = *(const unsigned far *)MK_FP(list_segment, list_offset - 2);

	for(;;) {
		const unsigned block = (mcb + 1);
		if(mcb_owner(mcb) && respal_id_at(block)) {
			respal_segment = block;
			return block;
		}
		const char flag = mcb_flag(mcb);
		mcb = (block + mcb_size(mcb));
		if(flag != 'M') {
			break;
		}
	}
	respal_segment = 0;
	return 0;
}

extern "C" int TH04_PASCAL respal_create(void)
{
	if(respal_exist()) {
		return 2;
	}
	const unsigned strategy = dos_strategy_get();
	int result = 0;
	int failed;

	dos_strategy_set(DOS_STRATEGY_BEST_FIT);
	unsigned segment = dos_alloc(RESPAL_PARAGRAPHS, failed);
	if(!failed) {
		// Keep the block below this program; otherwise take it from the top
		// of memory. master.lib does not check this second allocation.
		if(_CS < segment) {
			dos_free(segment);
			dos_strategy_set(DOS_STRATEGY_LAST_FIT);
			segment = dos_alloc(RESPAL_PARAGRAPHS, failed);
		}
		respal_segment = segment;
		mcb_owner(segment - 1) = MCB_OWNER_NONE;

		char far *p = (char far *)MK_FP(segment, 0);
		for(int i = 0; i < 16; i++) {
			p[i] = ((i < RESPAL_ID_LEN) ? RESPAL_ID[i] : 0);
		}
		result = 1;
	}
	dos_strategy_set(strategy);
	return result;
}

extern "C" void TH04_PASCAL respal_free(void)
{
	unsigned segment = respal_segment;

	// master.lib's test is inverted here: without a known segment, a palette
	// found in memory is left alone, and when none exists, segment 0 is
	// "freed".
	if(!segment && respal_exist()) {
		return;
	}
	dos_free(segment);
	respal_segment = 0;
}
