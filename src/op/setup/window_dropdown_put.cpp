typedef int screen_x_t;
typedef int screen_y_t;
typedef int pixel_t;
typedef int mswin_tile_amount_t;

static const pixel_t MSWIN_W = 16;
static const pixel_t MSWIN_H = 16;
static const pixel_t DROP_SPEED = 8;

enum setup_window_patnum_t {
	MSWIN_INSIDE = 0,
	MSWIN_MIDDLE_LEFT = 2,
	MSWIN_MIDDLE_BOTTOM = 3,
	MSWIN_MIDDLE_RIGHT = 4,
	MSWIN_LEFT_BOTTOM = 6,
	MSWIN_RIGHT_BOTTOM = 7,
};

struct window_t {
	mswin_tile_amount_t w;
	mswin_tile_amount_t h;
};
extern window_t window;

void far pascal egc_copy_rect_1_to_0_16(
	screen_x_t left, screen_y_t top, pixel_t w, pixel_t h
);
extern "C" void far pascal super_put(screen_x_t left, screen_y_t top, int patnum);

#pragma codeseg OP_NATIVE_TEXT OP_NATIVE_01
#include "src/op/setup/window_dropdown_put.inl"
#pragma codeseg
