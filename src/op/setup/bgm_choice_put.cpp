typedef unsigned char shiftjis_t;
typedef unsigned int vc2;
typedef int screen_y_t;

static const int CHOICE_LEFT = 48;
static const int CHOICE_TOP = 136;
static const int GLYPH_H = 16;

enum {
	SND_BGM_OFF = 0,
	SND_BGM_FM26 = 1,
	SND_BGM_FM86 = 2,
};

static const shiftjis_t BGM_CHOICE_FM86[] =
	"\203X\203e\203\214\203I\202e\202l\211\271\214\271";
static const shiftjis_t BGM_CHOICE_FM26[] =
	"\201@\225W\217\200\202e\202l\211\271\214\271\201@";
static const shiftjis_t BGM_CHOICE_OFF[] =
	"\201@\201@\211\271\212y\226\263\202\265\201@\201@";

extern "C" void far pascal graph_putsa_fx(
	int left, int top, int col, const shiftjis_t far *str
);

#ifdef TH04P
#pragma codeseg OP_NATIVE_TEXT OP_NATIVE_01
#else
#pragma codeseg OP_SETUP_TEXT op_setup_01
#endif
#include "src/op/setup/bgm_choice_put.inl"
#pragma codeseg
