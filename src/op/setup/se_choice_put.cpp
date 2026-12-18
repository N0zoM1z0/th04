typedef unsigned char shiftjis_t;
typedef unsigned int vc2;
typedef int screen_y_t;

static const int CHOICE_LEFT = 48;
static const int CHOICE_TOP = 136;
static const int GLYPH_H = 16;

enum {
	SND_SE_OFF = 0,
	SND_SE_FM = 1,
	SND_SE_BEEP = 2,
};

static const shiftjis_t SE_CHOICE_FM[] =
	"\201@\201@\202e\202l\211\271\214\271\201@\201@";
static const shiftjis_t SE_CHOICE_BEEP[] =
	"\201@\202a\202\205\202\205\202\220\211\271\214\271\201@";
static const shiftjis_t SE_CHOICE_OFF[] =
	"\201@ \214\370\211\312\211\271\226\263\202\265 \201@";

extern "C" void far pascal graph_putsa_fx(
	int left, int top, int col, const shiftjis_t far *str
);

#ifdef TH04P
#pragma codeseg OP_NATIVE_TEXT OP_NATIVE_01
#else
#pragma codeseg OP_SETUP_TEXT op_setup_01
#endif
#include "src/op/setup/se_choice_put.inl"
#pragma codeseg
