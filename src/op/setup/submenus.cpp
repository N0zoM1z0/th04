#include "src/shared/platform/types.hpp"
#include "src/shared/config/resident.hpp"
#include "src/shared/hardware/frame_delay.hpp"
#include "src/shared/hardware/input.hpp"
#include "src/shared/hardware/putsa.hpp"
#include "src/shared/hardware/v_colors.hpp"
#include "src/shared/sound/api.hpp"

struct setup_window_t { int w; int h; };
extern setup_window_t window;
extern shiftjis_t SETUP_BGM_CAPTION[];
extern shiftjis_t SETUP_SE_CAPTION[];

void pascal near singleline(screen_x_t left, screen_y_t top);
void pascal near dropdown(screen_x_t left, screen_y_t top);
void pascal near rollup(screen_x_t left, screen_y_t top);
void pascal near bgm_choice_put(int mode, vc2 col);
void pascal near se_choice_put(int mode, vc2 col);
void near bgm_help_put(void);
void near se_help_put(void);

static const int CAPTION_W = 52 * GLYPH_HALF_W;
static const int CAPTION_LEFT = (RES_X - CAPTION_W) / 2;
static const int CAPTION_TOP = 88;
static const int CHOICE_LEFT = 48;
static const int CHOICE_TOP = 136;
static const int CHOICE_W = 16 * GLYPH_HALF_W;
static const int HELP_LEFT = CHOICE_LEFT + 16 + CHOICE_W + 16;
static const int HELP_TOP = CHOICE_TOP;
static const int HELP_W = 46 * GLYPH_HALF_W;
static const int HELP_LINES = 9;


#pragma codeseg OP_NATIVE_TEXT OP_NATIVE_01

static const vc2 COL_INACTIVE = 0;
static const vc2 COL_ACTIVE = V_WHITE;

// ZUN's inline window animation and submenu macro, expanded in both menus as
// in the original.
inline void window_animate(
	screen_x_t content_left,
	screen_y_t content_top,
	pixel_t content_w,
	int content_lines,
	void (near pascal *near animate_func)(screen_x_t, screen_y_t)
) {
	window.w = ((16 + content_w + 16) / 16);
	if(content_lines != 1) {
		window.h = (((8 * 2) + (content_lines * GLYPH_H)) / 16);
	}
	animate_func((content_left - 16), (content_top - 8));
}

#define setup_submenu( \
	sel, \
	caption, \
	choice_count, \
	choice_default, \
	choice_put, \
	help_put, \
	increment_input \
) { \
	window_animate(CAPTION_LEFT, CAPTION_TOP, CAPTION_W, 1, singleline); \
	graph_putsa_fx(CAPTION_LEFT, CAPTION_TOP, V_WHITE, caption); \
	\
	window_animate(CHOICE_LEFT, CHOICE_TOP, CHOICE_W, choice_count, dropdown); \
	for(sel = 0; sel < choice_count; sel++) { \
		choice_put( \
			sel, ((sel == choice_default) ? COL_ACTIVE : COL_INACTIVE) \
		); \
	} \
	\
	window_animate(HELP_LEFT, HELP_TOP, HELP_W, HELP_LINES, dropdown); \
	help_put(); \
	\
	sel = choice_default; \
	while(1) { \
		input_wait_for_change(0); \
		frame_delay(1); \
		if((key_det & INPUT_OK) || (key_det & INPUT_SHOT)) { \
			break; \
		} \
		if(key_det & increment_input) { \
			choice_put(sel, COL_INACTIVE); \
			if(sel == (choice_count - 1)) { \
				sel = 0; \
			} else { \
				sel++; \
			} \
			choice_put(sel, COL_ACTIVE); \
		} \
		if(key_det & (~increment_input & (INPUT_UP | INPUT_DOWN))) { \
			choice_put(sel, COL_INACTIVE); \
			if(sel == 0) { \
				sel = (choice_count - 1); \
			} else { \
				sel--; \
			} \
			choice_put(sel, COL_ACTIVE); \
		} \
	} \
	\
	window_animate(HELP_LEFT, HELP_TOP, HELP_W, HELP_LINES, rollup); \
	window_animate(CHOICE_LEFT, CHOICE_TOP, CHOICE_W, choice_count, rollup); \
}

#include "src/op/setup/setup_bgm_menu.inl"
#include "src/op/setup/setup_se_menu.inl"
#pragma codeseg
